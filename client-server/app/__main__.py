"""
Main entry point for running the Tourism Recommendation System backend as a module.
Usage: python -m app
"""

import os

from .app import create_app

def main():
    """Main function to start the Flask application"""
    app = create_app()
    print("🚀 Starting Tourism Recommendation System Backend Server...")
    print("📍 Server running at: http://localhost:8000")
    print("🌐 CORS enabled for frontend at: http://localhost:5173")
    print("📊 Database: SQLite (tourism.db)")
    print("=" * 50)
    
    # Debug mode exposes the Werkzeug interactive debugger, which allows code
    # execution. Enable it only locally via FLASK_DEBUG=1.
    debug = os.environ.get("FLASK_DEBUG") == "1"
    host = os.environ.get("HOST", "127.0.0.1")
    app.run(debug=debug, host=host, port=int(os.environ.get("PORT", 8000)))

if __name__ == "__main__":
    main()