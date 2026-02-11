from datetime import datetime, date, timedelta
from flask import Blueprint, request, jsonify, render_template, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity, verify_jwt_in_request
from models import db, Task, User

# 创建蓝图
tasks_bp = Blueprint('tasks', __name__)

@tasks_bp.route('/admin/tasks', methods=['GET', 'POST'])
def admin_tasks():
    """管理员任务管理"""
    # 对于GET请求，暂时不要求JWT验证
    # 对于POST请求，需要JWT验证
    if request.method == 'GET':
        # GET请求，使用默认的管理员身份
        current_user = {'role': 'admin', 'username': 'admin'}
        
        # 在应用上下文中执行数据库操作
        with current_app.app_context():
            # 获取所有任务
            tasks = Task.query.all()
            tasks_list = []
            for task in tasks:
                tasks_list.append({
                    'id': task.id,
                    'name': task.name,
                    'type': task.type,
                    'leader': task.leader,
                    'standard': task.standard,
                    'week_start': task.week_start.strftime('%Y-%m-%d'),
                    'created_by': task.creator.username,
                    'created_at': task.created_at.strftime('%Y-%m-%d %H:%M:%S')
                })
        return render_template('admin/tasks.html', tasks=tasks_list, current_user=current_user)
    
    elif request.method == 'POST':
        # POST请求，需要JWT验证
        try:
            verify_jwt_in_request()
            current_user = get_jwt_identity()
            
            if current_user['role'] != 'admin':
                return jsonify({'code': 403, 'message': '权限不足'}), 403
        except Exception as e:
            return jsonify({'code': 401, 'message': '认证失败，请重新登录'}), 401
        
        # 创建新任务
        data = request.get_json()
        if not data:
            return jsonify({'code': 400, 'message': '请提供任务信息'}), 400
        
        name = data.get('name')
        task_type = data.get('type')
        leader = data.get('leader')
        standard = data.get('standard')
        week_start = data.get('week_start')
        
        if not name or not task_type or not leader or not standard or not week_start:
            return jsonify({'code': 400, 'message': '任务名称、类型、负责人、完成标准和周开始日期不能为空'}), 400
        
        # 解析周开始日期
        try:
            week_start_date = datetime.strptime(week_start, '%Y-%m-%d').date()
        except ValueError:
            return jsonify({'code': 400, 'message': '周开始日期格式错误'}), 400
        
        # 创建任务
        new_task = Task(
            name=name,
            type=task_type,
            leader=leader,
            standard=standard,
            week_start=week_start_date,
            created_by=current_user['id']
        )
        
        try:
            db.session.add(new_task)
            db.session.commit()
            return jsonify({'code': 201, 'message': '任务创建成功'}), 201
        except Exception as e:
            db.session.rollback()
            return jsonify({'code': 500, 'message': '任务创建失败，请稍后重试'}), 500

@tasks_bp.route('/member/tasks', methods=['GET'])
def member_tasks():
    """成员查看个人任务"""
    # 对于GET请求，暂时不要求JWT验证
    # 模拟用户信息，实际应该从JWT token中获取
    # 注意：这只是临时解决方案，生产环境中应该使用JWT验证
    current_user = {'id': 2, 'username': 'member1', 'role': 'member'}
    
    # 获取当前用户的任务
    tasks = Task.query.filter_by(leader=current_user['username']).all()
    tasks_list = []
    for task in tasks:
        # 获取最新进度
        latest_progress = task.progresses[-1] if task.progresses else None
        
        tasks_list.append({
            'id': task.id,
            'name': task.name,
            'type': task.type,
            'leader': task.leader,
            'standard': task.standard,
            'week_start': task.week_start.strftime('%Y-%m-%d'),
            'created_at': task.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'latest_progress': {
                'status': latest_progress.status if latest_progress else '未开始',
                'percentage': latest_progress.percentage if latest_progress else 0,
                'remark': latest_progress.remark if latest_progress else '',
                'submitted_at': latest_progress.submitted_at.strftime('%Y-%m-%d %H:%M:%S') if latest_progress else ''
            } if latest_progress else None
        })
    
    return render_template('member/tasks.html', tasks=tasks_list, current_user=current_user)

@tasks_bp.route('/tasks/<int:task_id>', methods=['GET', 'PUT', 'DELETE'])
@jwt_required()
def task_detail(task_id):
    """任务详情"""
    current_user = get_jwt_identity()
    
    # 查找任务
    task = Task.query.get(task_id)
    if not task:
        return jsonify({'code': 404, 'message': '任务不存在'}), 404
    
    if request.method == 'GET':
        # 获取任务详情
        return jsonify({
            'code': 200,
            'data': {
                'id': task.id,
                'name': task.name,
                'type': task.type,
                'leader': task.leader,
                'standard': task.standard,
                'week_start': task.week_start.strftime('%Y-%m-%d'),
                'created_by': task.creator.username,
                'created_at': task.created_at.strftime('%Y-%m-%d %H:%M:%S')
            }
        }), 200
    
    elif request.method == 'PUT':
        # 更新任务
        if current_user['role'] != 'admin':
            return jsonify({'code': 403, 'message': '权限不足'}), 403
        
        data = request.get_json()
        if not data:
            return jsonify({'code': 400, 'message': '请提供更新信息'}), 400
        
        task.name = data.get('name', task.name)
        task.type = data.get('type', task.type)
        task.leader = data.get('leader', task.leader)
        task.standard = data.get('standard', task.standard)
        
        if 'week_start' in data:
            try:
                task.week_start = datetime.strptime(data['week_start'], '%Y-%m-%d').date()
            except ValueError:
                return jsonify({'code': 400, 'message': '周开始日期格式错误'}), 400
        
        try:
            db.session.commit()
            return jsonify({'code': 200, 'message': '任务更新成功'}), 200
        except Exception as e:
            db.session.rollback()
            return jsonify({'code': 500, 'message': '任务更新失败，请稍后重试'}), 500
    
    elif request.method == 'DELETE':
        # 删除任务
        if current_user['role'] != 'admin':
            return jsonify({'code': 403, 'message': '权限不足'}), 403
        
        try:
            db.session.delete(task)
            db.session.commit()
            return jsonify({'code': 200, 'message': '任务删除成功'}), 200
        except Exception as e:
            db.session.rollback()
            return jsonify({'code': 500, 'message': '任务删除失败，请稍后重试'}), 500
