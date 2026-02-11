from datetime import datetime, date, timedelta
from flask import Blueprint, request, jsonify, render_template, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from backend.models import db, Task, Progress, User
from backend.services.email_service import EmailService

# 创建蓝图
reminder_bp = Blueprint('reminder', __name__)

@reminder_bp.route('/admin/reminder', methods=['GET', 'POST'])
def admin_reminder():
    """管理员提醒管理"""
    # 对于GET请求，暂时不要求JWT验证
    # 对于POST请求，需要JWT验证
    if request.method == 'POST':
        jwt_required()
        current_user = get_jwt_identity()
        
        if current_user['role'] != 'admin':
            return jsonify({'code': 403, 'message': '权限不足'}), 403
    else:
        # GET请求，使用默认的管理员身份
        current_user = {'role': 'admin', 'username': 'admin'}
    
    if request.method == 'GET':
        # 在应用上下文中执行数据库操作
        with current_app.app_context():
            # 检查需要提醒的用户
            reminder_users = check_reminder_users()
        return render_template('admin/reminder.html', reminder_users=reminder_users, current_user=current_user)
    
    elif request.method == 'POST':
        # 手动发送提醒
        data = request.get_json()
        if not data:
            return jsonify({'code': 400, 'message': '请提供提醒信息'}), 400
        
        user_ids = data.get('user_ids')
        reminder_type = data.get('type', 'normal')
        
        if not user_ids:
            return jsonify({'code': 400, 'message': '请选择要提醒的用户'}), 400
        
        # 发送提醒邮件
        email_service = EmailService()
        success_count = 0
        
        for user_id in user_ids:
            user = User.query.get(user_id)
            if user:
                try:
                    email_service.send_reminder_email(
                        to_email=user.email,
                        username=user.username,
                        reminder_type=reminder_type
                    )
                    success_count += 1
                except Exception as e:
                    print(f"发送邮件失败：{e}")
        
        return jsonify({'code': 200, 'message': f'提醒邮件发送成功，共发送 {success_count} 封'}), 200

def check_reminder_users():
    """检查需要提醒的用户"""
    today = date.today()
    yesterday = today - timedelta(days=1)
    two_days_ago = today - timedelta(days=2)
    
    # 获取所有成员
    members = User.query.filter_by(role='member').all()
    
    reminder_users = []
    
    for member in members:
        # 检查今天是否提交了进度
        today_progress = Progress.query.filter_by(
            user_id=member.id
        ).filter(
            db.func.date(Progress.submitted_at) == today
        ).first()
        
        # 检查昨天是否提交了进度
        yesterday_progress = Progress.query.filter_by(
            user_id=member.id
        ).filter(
            db.func.date(Progress.submitted_at) == yesterday
        ).first()
        
        # 检查前天是否提交了进度
        two_days_ago_progress = Progress.query.filter_by(
            user_id=member.id
        ).filter(
            db.func.date(Progress.submitted_at) == two_days_ago
        ).first()
        
        # 检查是否需要提醒
        reminder_type = None
        if not today_progress:
            if not yesterday_progress and not two_days_ago_progress:
                # 连续3天未提交
                reminder_type = 'serious'
            elif not yesterday_progress:
                # 连续2天未提交
                reminder_type = 'warning'
            else:
                # 当天未提交
                reminder_type = 'normal'
        
        # 检查进度是否滞后
        # 这里简化处理，假设任务应该每天有一定进度
        # 实际应用中可以根据任务的开始日期和截止日期计算合理进度
        user_tasks = Task.query.filter_by(leader=member.username).all()
        for task in user_tasks:
            if task.progresses:
                latest_progress = task.progresses[-1]
                # 假设任务已经开始超过3天，但进度仍为0
                if (today - task.created_at.date()).days > 3 and latest_progress.percentage == 0:
                    reminder_type = 'lagging'
                    break
        
        if reminder_type:
            reminder_users.append({
                'id': member.id,
                'username': member.username,
                'email': member.email,
                'reminder_type': reminder_type
            })
    
    return reminder_users

def send_daily_reminders():
    """发送每日提醒"""
    # 检查需要提醒的用户
    reminder_users = check_reminder_users()
    
    # 发送提醒邮件
    email_service = EmailService()
    
    for user_info in reminder_users:
        try:
            email_service.send_reminder_email(
                to_email=user_info['email'],
                username=user_info['username'],
                reminder_type=user_info['reminder_type']
            )
        except Exception as e:
            print(f"发送邮件失败：{e}")
