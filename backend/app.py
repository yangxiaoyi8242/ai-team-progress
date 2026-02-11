import os
from flask import Flask, render_template, redirect, url_for, request
from flask_jwt_extended import JWTManager
from datetime import datetime, date

# 获取项目根目录
basedir = os.path.abspath(os.path.dirname(__file__))
project_root = os.path.join(basedir, '..')

# 创建Flask应用
app = Flask(__name__, 
            template_folder=os.path.join(project_root, 'frontend', 'templates'),
            static_folder=os.path.join(project_root, 'frontend', 'static'))

# 加载配置
app.config.from_object('config.Config')

# 导入数据库模型
from models import db, User

# 初始化数据库
db.init_app(app)

with app.app_context():
    db.create_all()
    
    # 创建默认管理员用户
    from passlib.hash import pbkdf2_sha256
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        admin = User(
            username='admin',
            password_hash=pbkdf2_sha256.hash('admin123'),
            role='admin',
            email='admin@example.com'
        )
        db.session.add(admin)
        db.session.commit()
    
    # 创建默认成员用户
    members = [
        {'username': 'member1', 'password': 'member123', 'role': 'member', 'email': 'member1@example.com'},
        {'username': 'member2', 'password': 'member123', 'role': 'member', 'email': 'member2@example.com'},
        {'username': 'member3', 'password': 'member123', 'role': 'member', 'email': 'member3@example.com'}
    ]
    
    for member_data in members:
        member = User.query.filter_by(username=member_data['username']).first()
        if not member:
            member = User(
                username=member_data['username'],
                password_hash=pbkdf2_sha256.hash(member_data['password']),
                role=member_data['role'],
                email=member_data['email']
            )
            db.session.add(member)
            db.session.commit()

# 初始化JWT
jwt = JWTManager(app)

# 导入路由
from routes.auth import auth_bp
from routes.tasks import tasks_bp
from routes.progress import progress_bp
from routes.files import files_bp
from routes.summary import summary_bp
from routes.reminder import reminder_bp

# 注意：暂时移除了定时任务调度器，因为Python 3.13与APScheduler兼容性问题
# 后续可以手动触发提醒邮件和汇总生成功能

# 注册蓝图
app.register_blueprint(auth_bp, url_prefix='/auth')
app.register_blueprint(tasks_bp)
app.register_blueprint(progress_bp)
app.register_blueprint(files_bp)
app.register_blueprint(summary_bp)
app.register_blueprint(reminder_bp)

# 首页
@app.route('/')
def index():
    return redirect(url_for('auth.login'))

# 管理员首页
@app.route('/admin')
def admin_home():
    # 从请求头获取token并解析用户信息
    from flask_jwt_extended import get_jwt_identity
    try:
        user_info = get_jwt_identity()
        # 传递用户信息给模板
        return render_template('admin/index.html', current_user={'username': user_info.get('username', 'admin')})
    except Exception as e:
        # 如果没有token或解析失败，使用默认值
        return render_template('admin/index.html', current_user={'username': 'admin'})

# 成员首页
@app.route('/member')
def member_home():
    # 从请求头获取token并解析用户信息
    from flask_jwt_extended import get_jwt_identity
    try:
        user_info = get_jwt_identity()
        # 传递用户信息给模板
        return render_template('member/index.html', current_user={'username': user_info.get('username', 'member')})
    except Exception as e:
        # 如果没有token或解析失败，使用默认值
        return render_template('member/index.html', current_user={'username': 'member'})

# 404页面
@app.errorhandler(404)
def page_not_found(e):
    return render_template('common/404.html'), 404

# 500页面
@app.errorhandler(500)
def internal_server_error(e):
    return render_template('common/500.html'), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
