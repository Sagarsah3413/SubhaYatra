"""
JWT Authentication Module
Provides token generation, validation, and authentication decorators
"""
import jwt
import os
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash

# JWT Configuration
JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY')
if not JWT_SECRET_KEY:
    # Refuse to sign or accept admin tokens with a guessable default secret.
    raise RuntimeError(
        'JWT_SECRET_KEY environment variable is required. '
        'Set it to a long random string (see client-server/.env.example).'
    )
JWT_ALGORITHM = 'HS256'
JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)  # Access token expires in 24 hours
JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=30)  # Refresh token expires in 30 days

# Token blacklist (in production, use Redis or database)
TOKEN_BLACKLIST = set()


def generate_token(user_id, username, role='user', token_type='access'):
    """
    Generate JWT token
    
    Args:
        user_id: User ID
        username: Username
        role: User role (user, admin)
        token_type: Token type (access, refresh)
    
    Returns:
        JWT token string
    """
    expiration = JWT_ACCESS_TOKEN_EXPIRES if token_type == 'access' else JWT_REFRESH_TOKEN_EXPIRES
    
    payload = {
        'user_id': user_id,
        'username': username,
        'role': role,
        'type': token_type,
        'exp': datetime.utcnow() + expiration,
        'iat': datetime.utcnow()
    }
    
    token = jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    return token


def decode_token(token):
    """
    Decode and validate JWT token
    
    Args:
        token: JWT token string
    
    Returns:
        Decoded payload or None if invalid
    """
    try:
        # Check if token is blacklisted
        if token in TOKEN_BLACKLIST:
            return None
        
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        return None  # Token expired
    except jwt.InvalidTokenError:
        return None  # Invalid token


def blacklist_token(token):
    """Add token to blacklist (for logout)"""
    TOKEN_BLACKLIST.add(token)


def token_required(f):
    """
    Decorator to protect routes - requires valid JWT token
    Usage: @token_required
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        
        # Get token from Authorization header
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            try:
                # Expected format: "Bearer <token>"
                token = auth_header.split(' ')[1]
            except IndexError:
                return jsonify({
                    'error': 'Invalid token format',
                    'message': 'Token format should be: Bearer <token>'
                }), 401
        
        if not token:
            return jsonify({
                'error': 'Authentication required',
                'message': 'No token provided'
            }), 401
        
        # Decode and validate token
        payload = decode_token(token)
        if not payload:
            return jsonify({
                'error': 'Invalid or expired token',
                'message': 'Please login again'
            }), 401
        
        # Add user info to request context
        request.current_user = {
            'user_id': payload['user_id'],
            'username': payload['username'],
            'role': payload['role']
        }
        
        return f(*args, **kwargs)
    
    return decorated


def admin_required(f):
    """
    Decorator to protect admin-only routes
    Usage: @admin_required
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        
        # Get token from Authorization header
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            try:
                token = auth_header.split(' ')[1]
            except IndexError:
                return jsonify({
                    'error': 'Invalid token format',
                    'message': 'Token format should be: Bearer <token>'
                }), 401
        
        if not token:
            return jsonify({
                'error': 'Authentication required',
                'message': 'No token provided'
            }), 401
        
        # Decode and validate token
        payload = decode_token(token)
        if not payload:
            return jsonify({
                'error': 'Invalid or expired token',
                'message': 'Please login again'
            }), 401
        
        # Check if user is admin
        if payload.get('role') not in ['admin', 'superadmin']:
            return jsonify({
                'error': 'Access denied',
                'message': 'Admin privileges required'
            }), 403
        
        # Add user info to request context
        request.current_user = {
            'user_id': payload['user_id'],
            'username': payload['username'],
            'role': payload['role']
        }
        
        return f(*args, **kwargs)
    
    return decorated


# ── Clerk end-user authentication ───────────────────────────────────────────
#
# The frontend sends the Clerk session token as `Authorization: Bearer <jwt>`.
# It is verified here against Clerk's JWKS (RS256). The verified `sub` claim is
# the Clerk user id; client-supplied `X-Clerk-User-Id` headers are never trusted
# on their own.
#
# Configuration (first match wins):
#   CLERK_JWKS_URL          full JWKS URL
#   CLERK_ISSUER            Clerk Frontend API URL, e.g. https://foo.clerk.accounts.dev
#   CLERK_PUBLISHABLE_KEY   pk_test_/pk_live_ key; the issuer is decoded from it
#   VITE_CLERK_PUBLISHABLE_KEY  same, if the frontend env file is shared
#
# Local development / tests only: CLERK_AUTH_INSECURE_DEV=1 falls back to the
# unverified `X-Clerk-User-Id` header when no Bearer token is present. Never set
# it in production.

_jwks_client = None
_jwks_url_cached = None


def _clerk_issuer():
    issuer = os.environ.get('CLERK_ISSUER')
    if issuer:
        return issuer.rstrip('/')
    pk = (os.environ.get('CLERK_PUBLISHABLE_KEY')
          or os.environ.get('VITE_CLERK_PUBLISHABLE_KEY'))
    if pk and pk.count('_') >= 2:
        import base64
        encoded = pk.split('_', 2)[2]
        encoded += '=' * (-len(encoded) % 4)
        try:
            host = base64.b64decode(encoded).decode('utf-8').rstrip('$')
            if host:
                return f'https://{host}'
        except (ValueError, UnicodeDecodeError):
            return None
    return None


def _clerk_jwks_client():
    """Return a cached PyJWKClient for the configured Clerk instance, or None."""
    global _jwks_client, _jwks_url_cached
    url = os.environ.get('CLERK_JWKS_URL')
    if not url:
        issuer = _clerk_issuer()
        if issuer:
            url = f'{issuer}/.well-known/jwks.json'
    if not url:
        return None
    if _jwks_client is None or _jwks_url_cached != url:
        _jwks_client = jwt.PyJWKClient(url, cache_keys=True)
        _jwks_url_cached = url
    return _jwks_client


def verify_clerk_token(token):
    """Verify a Clerk session JWT. Returns the Clerk user id (`sub`) or None."""
    client = _clerk_jwks_client()
    if client is None or not token:
        return None
    try:
        signing_key = client.get_signing_key_from_jwt(token)
        issuer = _clerk_issuer()
        payload = jwt.decode(
            token,
            signing_key.key,
            algorithms=['RS256'],
            issuer=issuer if issuer else None,
            options={'verify_aud': False, 'verify_iss': bool(issuer)},
            leeway=10,
        )
    except Exception:  # invalid signature, expired, JWKS fetch error, ...
        return None
    return payload.get('sub')


def _bearer_token():
    auth_header = request.headers.get('Authorization', '')
    if auth_header.startswith('Bearer '):
        return auth_header[7:].strip() or None
    return None


def _insecure_dev_mode():
    return os.environ.get('CLERK_AUTH_INSECURE_DEV') == '1'


def get_verified_clerk_id():
    """
    Return the Clerk user id of the caller, verified from the Bearer session
    token, or None when the caller is anonymous / the token is invalid.
    """
    token = _bearer_token()
    if token:
        clerk_id = verify_clerk_token(token)
        if clerk_id:
            return clerk_id
    if _insecure_dev_mode():
        return request.headers.get('X-Clerk-User-Id') or None
    return None


def clerk_user_required(f):
    """
    Decorator for routes used by Clerk-authenticated end users.

    Verifies the Clerk session token (see `get_verified_clerk_id`) and sets
    `request.current_user = {'user_id': <clerk_id>, 'user_name': ..., 'role': 'user'}`.
    Usage: @clerk_user_required
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        clerk_id = get_verified_clerk_id()

        if not clerk_id:
            return jsonify({
                'error': 'Authentication required',
                'message': 'Valid Clerk session token required'
            }), 401

        request.current_user = {
            'user_id': clerk_id,
            'user_name': request.headers.get('X-Clerk-User-Name'),
            'role': 'user',
        }

        return f(*args, **kwargs)

    return decorated


def optional_token(f):
    """
    Decorator for routes that work with or without token
    If token is provided and valid, user info is added to request
    Usage: @optional_token
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        
        # Get token from Authorization header
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            try:
                token = auth_header.split(' ')[1]
            except IndexError:
                pass
        
        if token:
            payload = decode_token(token)
            if payload:
                request.current_user = {
                    'user_id': payload['user_id'],
                    'username': payload['username'],
                    'role': payload['role']
                }
            else:
                request.current_user = None
        else:
            request.current_user = None
        
        return f(*args, **kwargs)
    
    return decorated


# Password hashing utilities
def hash_password(password):
    """Hash password using werkzeug"""
    return generate_password_hash(password, method='pbkdf2:sha256')


def verify_password(password, hashed_password):
    """Verify password against hash"""
    return check_password_hash(hashed_password, password)
