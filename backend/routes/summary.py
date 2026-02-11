from datetime import datetime, date, timedelta
from flask import Blueprint, request, jsonify, render_template, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from backend.models import db, Task, Progress, File, User
from backend.services.llm_client import LLMClient

# 创建蓝图
summary_bp = Blueprint('summary', __name__)

@summary_bp.route('/admin/summary', methods=['GET', 'POST'])
def admin_summary():
    """管理员汇总管理"""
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
            # 获取今日汇总
            today = date.today()
            summary = generate_daily_summary(today)
        return render_template('admin/summary.html', summary=summary, current_user=current_user)
    
    elif request.method == 'POST':
        # 手动触发汇总
        data = request.get_json()
        if not data:
            return jsonify({'code': 400, 'message': '请提供汇总日期'}), 400
        
        summary_date = data.get('date')
        if not summary_date:
            return jsonify({'code': 400, 'message': '汇总日期不能为空'}), 400
        
        try:
            summary_date = datetime.strptime(summary_date, '%Y-%m-%d').date()
        except ValueError:
            return jsonify({'code': 400, 'message': '日期格式错误'}), 400
        
        # 生成汇总
        summary = generate_daily_summary(summary_date)
        return jsonify({'code': 200, 'message': '汇总生成成功', 'summary': summary}), 200

@summary_bp.route('/member/summary', methods=['GET'])
@jwt_required()
def member_summary():
    """成员查看个人汇总"""
    current_user = get_jwt_identity()
    
    # 获取今日汇总
    today = date.today()
    summary = generate_daily_summary(today)
    
    # 提取与当前用户相关的部分
    user_summary = {
        'date': summary['date'],
        'user_progress': []
    }
    
    for item in summary['members_progress']:
        if item['username'] == current_user['username']:
            user_summary['user_progress'] = item['tasks']
            break
    
    return render_template('member/summary.html', summary=user_summary, current_user=current_user)

def generate_daily_summary(summary_date):
    """生成每日汇总"""
    # 获取当天的任务和进度
    # 这里简化处理，获取所有任务的最新进度
    tasks = Task.query.all()
    
    # 组织数据
    summary_data = {
        'date': summary_date.strftime('%Y-%m-%d'),
        'tasks': [],
        'submitted_users': [],
        'unsubmitted_users': [],
        'members_progress': []
    }
    
    # 收集所有用户
    users = User.query.filter_by(role='member').all()
    user_set = set()
    for user in users:
        user_set.add(user.username)
    
    # 收集所有任务
    for task in tasks:
        summary_data['tasks'].append({
            'id': task.id,
            'name': task.name,
            'type': task.type,
            'leader': task.leader
        })
    
    # 收集已提交进度的用户
    submitted_users_set = set()
    for task in tasks:
        # 获取最新进度
        if task.progresses:
            latest_progress = task.progresses[-1]
            # 检查是否是今天提交的
            if latest_progress.submitted_at.date() == summary_date:
                submitted_users_set.add(latest_progress.user.username)
    
    summary_data['submitted_users'] = list(submitted_users_set)
    summary_data['unsubmitted_users'] = list(user_set - submitted_users_set)
    
    # 收集各成员的进度
    for user in users:
        user_progress = {
            'username': user.username,
            'tasks': []
        }
        
        # 获取用户的所有任务
        user_tasks = Task.query.filter_by(leader=user.username).all()
        
        for task in user_tasks:
            # 获取最新进度
            latest_progress = task.progresses[-1] if task.progresses else None
            
            # 获取最新文件版本
            latest_file = None
            task_files = File.query.filter_by(task_id=task.id, user_id=user.id).all()
            if task_files:
                latest_file = task_files[-1]
            
            task_progress = {
                'id': task.id,
                'name': task.name,
                'type': task.type,
                'status': latest_progress.status if latest_progress else '未开始',
                'percentage': latest_progress.percentage if latest_progress else 0,
                'remark': latest_progress.remark if latest_progress else '',
                'submitted_at': latest_progress.submitted_at.strftime('%Y-%m-%d %H:%M:%S') if latest_progress else '',
                'latest_file': {
                    'filename': latest_file.filename if latest_file else '',
                    'version': latest_file.version if latest_file else '',
                    'upload_time': latest_file.upload_time.strftime('%Y-%m-%d %H:%M:%S') if latest_file else ''
                } if latest_file else None
            }
            
            user_progress['tasks'].append(task_progress)
        
        summary_data['members_progress'].append(user_progress)
    
    # 调用大模型生成汇总
    llm_client = LLMClient()
    summary_text = llm_client.generate_summary(summary_data)
    
    summary_data['summary_text'] = summary_text
    return summary_data
