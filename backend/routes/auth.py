from flask import Blueprint, request, jsonify, render_template, redirect, url_for
from flask_jwt_extended import create_access_token
from passlib.hash import pbkdf2_sha256

# 创建蓝图
auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """用户登录"""
    if request.method == 'GET':
        return render_template('auth/login.html')
    
    # POST请求
    data = request.get_json()
    if not data:
        return jsonify({'code': 400, 'message': '请提供登录信息'}), 400
    
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'code': 400, 'message': '用户名和密码不能为空'}), 400
    
    # 从数据库中查询用户
    from models import db, User
    user = User.query.filter_by(username=username).first()
    
    if not user:
        return jsonify({'code': 401, 'message': '用户名或密码错误'}), 401
    
    # 验证密码
    if not pbkdf2_sha256.verify(password, user.password_hash):
        return jsonify({'code': 401, 'message': '用户名或密码错误'}), 401
    
    # 创建访问令牌
    access_token = create_access_token(identity={'id': user.id, 'username': user.username, 'role': user.role})
    
    # 根据用户角色返回不同的重定向地址
    redirect_url = '/admin' if user.role == 'admin' else '/member'
    
    return jsonify({'code': 200, 'message': '登录成功', 'access_token': access_token, 'role': user.role, 'redirect': redirect_url})

@auth_bp.route('/register', methods=['POST'])
def register():
    """用户注册"""
    # 导入数据库模型
    from backend.models import db, User
    
    data = request.get_json()
    if not data:
        return jsonify({'code': 400, 'message': '请提供注册信息'}), 400
    
    username = data.get('username')
    password = data.get('password')
    email = data.get('email')
    role = data.get('role', 'member')
    
    if not username or not password or not email:
        return jsonify({'code': 400, 'message': '用户名、密码和邮箱不能为空'}), 400
    
    try:
        # 检查用户名是否已存在
        if User.query.filter_by(username=username).first():
            return jsonify({'code': 400, 'message': '用户名已存在'}), 400
        
        # 检查邮箱是否已存在
        if User.query.filter_by(email=email).first():
            return jsonify({'code': 400, 'message': '邮箱已存在'}), 400
        
        # 哈希密码
        password_hash = pbkdf2_sha256.hash(password)
        
        # 创建用户
        new_user = User(
            username=username,
            password_hash=password_hash,
            role=role,
            email=email
        )
        
        db.session.add(new_user)
        db.session.commit()
        return jsonify({'code': 201, 'message': '注册成功'}), 201
    except Exception as e:
        print(f"注册错误: {e}")
        db.session.rollback()
        return jsonify({'code': 500, 'message': '注册失败，请稍后重试'}), 500

@auth_bp.route('/logout')
def logout():
    """用户登出"""
    return redirect(url_for('auth.login'))
