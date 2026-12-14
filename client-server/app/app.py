"""
Flask application factory.
"""

import os

from werkzeug.middleware.proxy_fix import ProxyFix
from flask import Flask, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

from flask_migrate import Migrate

from .database import database_uri, db, engine_options

# Load .env from client-server/
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))


# Tables kept in the database after their feature was cut: never autogenerate a drop for them.
RETIRED_TABLES = {"newsletter_subscribers"}


def include_object(obj, name, type_, reflected, compare_to):
    return not (type_ == "table" and reflected and compare_to is None and name in RETIRED_TABLES)


def create_app():
    app = Flask(__name__, instance_relative_config=False)
    # Trust X-Forwarded-For only for the proxy hops we run behind (Render: 1), so a client
    # cannot pick its own IP by sending the header. request.remote_addr is then the real client.
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=int(os.getenv("PROXY_HOPS", "1")), x_proto=1)

    # ── Database ──────────────────────────────────────────────────────────────
    # DATABASE_URL (Neon Postgres) in production; client-server/tourism.db locally.
    app.config["SQLALCHEMY_DATABASE_URI"] = database_uri()
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = engine_options(app.config["SQLALCHEMY_DATABASE_URI"])
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # ── CORS ──────────────────────────────────────────────────────────────────
    # Allowed origins: localhost for dev + the deployed frontend(s).
    # Extra production origins can be added via the CORS_ORIGINS env var
    # (comma-separated) without a code change.
    default_origins = [
        "http://localhost:5173", "http://localhost:5174", "http://localhost:5175",
        "http://127.0.0.1:5173", "http://127.0.0.1:5174",
        "https://roamiowanderly.vercel.app",
    ]
    extra_origins = [
        o.strip() for o in os.environ.get("CORS_ORIGINS", "").split(",") if o.strip()
    ]
    CORS(app, origins=default_origins + extra_origins, supports_credentials=True)

    # ── Init DB (creates all tables) ──────────────────────────────────────────
    from .database import init_db
    init_db(app)
    # Schema changes ship as Alembic migrations (flask db upgrade); see migrations/.
    Migrate(app, db, directory=os.path.join(os.path.dirname(__file__), '..', 'migrations'),
            include_object=include_object)

    # ── Register blueprints ───────────────────────────────────────────────────
    from .routes.users        import users_bp
    from .routes.places       import places_bp
    from .routes.hotels       import hotels_bp
    from .routes.restaurants  import restaurants_bp
    from .routes.reviews      import reviews_bp
    from .routes.wishlist     import wishlist_bp
    from .routes.search       import search_bp
    from .routes.recommendations import recommendations_bp
    from .routes.admin        import admin_bp
    from .routes.chat_routes  import chat_bp
    from .routes.contact      import contact_bp
    from .routes.itinerary    import itinerary_bp
    from .routes.conditions   import conditions_bp
    from .routes.providers    import providers_bp

    app.register_blueprint(users_bp,           url_prefix="/api")
    app.register_blueprint(places_bp,          url_prefix="/api")
    app.register_blueprint(hotels_bp,          url_prefix="/api")
    app.register_blueprint(restaurants_bp,     url_prefix="/api")
    app.register_blueprint(reviews_bp,         url_prefix="/api")
    app.register_blueprint(wishlist_bp,        url_prefix="/api")
    app.register_blueprint(search_bp,          url_prefix="/api")
    app.register_blueprint(recommendations_bp, url_prefix="/api")
    app.register_blueprint(admin_bp,           url_prefix="/api")
    app.register_blueprint(chat_bp,            url_prefix="/api/chat")
    app.register_blueprint(contact_bp,         url_prefix="/api")
    app.register_blueprint(itinerary_bp,       url_prefix="/api")
    app.register_blueprint(conditions_bp,      url_prefix="/api")
    app.register_blueprint(providers_bp,       url_prefix="/api")

    @app.route("/")
    def index():
        return jsonify({"message": "Tourism API is running."})

    # ── Serve dataset images as static files ──────────────────────────────────
    import os as _os
    from flask import send_from_directory

    datasets_path = _os.path.abspath(_os.path.join(_os.path.dirname(__file__), '..', 'datasets'))

    @app.route('/api/images/destinations/<path:filename>')
    def serve_destination_image(filename):
        from urllib.parse import unquote
        filename = unquote(filename)
        folder = _os.path.join(datasets_path, 'destination_images')
        return send_from_directory(folder, filename)

    @app.route('/api/images/web/<path:filename>')
    def serve_web_image(filename):
        # Wikimedia Commons photos stored locally as WebP. File names are
        # "<place_id>-l.webp" / "<place_id>-c.webp"; they change only when the
        # fetch script re-picks a photo, so a week of browser caching is safe.
        folder = _os.path.join(datasets_path, 'web_images')
        return send_from_directory(folder, filename, max_age=7 * 24 * 3600)

    @app.route('/api/images/hotels/<path:filename>')
    def serve_hotel_image(filename):
        from urllib.parse import unquote
        filename = unquote(filename)
        folder = _os.path.join(datasets_path, 'hotel_images')
        return send_from_directory(folder, filename)

    @app.route('/api/images/restaurants/<path:filename>')
    def serve_restaurant_image(filename):
        from urllib.parse import unquote
        filename = unquote(filename)
        folder = _os.path.join(datasets_path, 'restaurant_images')
        return send_from_directory(folder, filename)

    return app

if __name__ == "__main__":
    app = create_app()
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1", port=5000)
