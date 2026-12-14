"""Users routes — sync from Clerk, login/logout tracking."""

from flask import Blueprint, request, jsonify
from ..database import db
from ..models import User
from ..auth import get_verified_clerk_id

users_bp = Blueprint('users', __name__)


@users_bp.route('/users/sync', methods=['POST'])
def sync_user():
    """
    Called by frontend on every Clerk login.
    Creates or updates the User row, records login in session_history.
    Returns: { user, message }
    """
    data     = request.get_json() or {}
    clerk_id = get_verified_clerk_id()
    email    = data.get('email')
    if not clerk_id:
        return jsonify({'error': 'Authentication required'}), 401
    if not email:
        return jsonify({'error': 'email required'}), 400

    ip = request.remote_addr
    ua = request.headers.get('User-Agent', '')

    user = User.query.filter_by(clerk_id=clerk_id).first()
    if user:
        user.email      = email
        user.name       = data.get('name', user.name)
        user.avatar_url = data.get('avatar_url', user.avatar_url)
    else:
        user = User(clerk_id=clerk_id, email=email,
                    name=data.get('name'), avatar_url=data.get('avatar_url'),
                    total_logins=0)
        db.session.add(user)

    user.record_login(ip=ip, ua=ua)
    db.session.commit()
    return jsonify({'user': user.to_dict(), 'message': 'Login recorded'})


@users_bp.route('/users/logout', methods=['POST'])
def logout_user():
    """
    Called by frontend on Clerk sign-out.
    Closes the last open session and calculates duration.
    Body: { clerk_id }
    """
    data     = request.get_json() or {}
    clerk_id = get_verified_clerk_id()
    if not clerk_id:
        return jsonify({'error': 'clerk_id required'}), 400

    user = User.query.filter_by(clerk_id=clerk_id).first()
    if user:
        user.record_logout()
        db.session.commit()
    return jsonify({'message': 'Logout recorded'})


@users_bp.route('/users/me', methods=['GET'])
def get_me():
    clerk_id = get_verified_clerk_id()
    if not clerk_id:
        return jsonify({'error': 'Not authenticated'}), 401
    user = User.query.filter_by(clerk_id=clerk_id).first()
    if not user:
        return jsonify({'error': 'User not found'}), 404
    return jsonify(user.to_dict())
