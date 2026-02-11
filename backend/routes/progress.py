from datetime import datetime
from flask import Blueprint, request, jsonify, render_template, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from backend.models import db, Progress, Task, User

# 创建蓝图
progress_bp = Blueprint('progress', __name__)

@progress_bp.route('/admin/progress', methods=['GET'])
def admin_progress():
    """管理员查看所有进度"""
    # 暂时不要求JWT验证
    current_user = {'role': 'admin', 'username': 'admin'}
    
    # 在应用上下文中执行数据库操作
    with current_app.app_context():
        # 获取所有进度
        progresses = Progress.query.all()
        progresses_list = []
        for progress in progresses:
            progresses_list.append({
                'id': progress.id,
                'task_id': progress.task.id,
                'task_name': progress.task.name,
                'user_id': progress.user.id,
                'username': progress.user.username,
                'status': progress.status,
                'percentage': progress.percentage,
                'remark': progress.remark,
                'submitted_at': progress.submitted_at.strftime('%Y-%m-%d %H:%M:%S')
            })
    
    return render_template('admin/progress.html', progresses=progresses_list, current_user=current_user)

@progress_bp.route('/member/progress', methods=['GET', 'POST'])
@jwt_required()
def member_progress():
    """成员进度上报"""
    current_user = get_jwt_identity()
    
    if request.method == 'GET':
        # 获取当前用户的所有进度
        user = User.query.filter_by(username=current_user['username']).first()
        progresses = Progress.query.filter_by(user_id=user.id).all()
        
        progresses_list = []
        for progress in progresses:
            progresses_list.append({
                'id': progress.id,
                'task_id': progress.task.id,
                'task_name': progress.task.name,
                'status': progress.status,
                'percentage': progress.percentage,
                'remark': progress.remark,
                'submitted_at': progress.submitted_at.strftime('%Y-%m-%d %H:%M:%S')
            })
        
        return render_template('member/progress.html', progresses=progresses_list, current_user=current_user)
    
    elif request.method == 'POST':
        # 上报进度
        data = request.get_json()
        if not data:
            return jsonify({'code': 400, 'message': '请提供进度信息'}), 400
        
        task_id = data.get('task_id')
        status = data.get('status')
        percentage = data.get('percentage')
        remark = data.get('remark')
        
        if not task_id or not status:
            return jsonify({'code': 400, 'message': '任务ID和状态不能为空'}), 400
        
        # 查找任务
        task = Task.query.get(task_id)
        if not task:
            return jsonify({'code': 404, 'message': '任务不存在'}), 404
        
        # 验证任务负责人
        if task.leader != current_user['username']:
            return jsonify({'code': 403, 'message': '您不是该任务的负责人'}), 403
        
        # 对成果性任务，必须提供百分比
        if task.type == 'result' and percentage is None:
            return jsonify({'code': 400, 'message': '成果性任务必须提供进度百分比'}), 400
        
        # 验证百分比范围
        if percentage is not None and (percentage < 0 or percentage > 100):
            return jsonify({'code': 400, 'message': '进度百分比必须在0-100之间'}), 400
        
        # 创建进度记录
        new_progress = Progress(
            task_id=task_id,
            user_id=current_user['id'],
            status=status,
            percentage=percentage,
            remark=remark
        )
        
        try:
            db.session.add(new_progress)
            db.session.commit()
            return jsonify({'code': 201, 'message': '进度上报成功'}), 201
        except Exception as e:
            db.session.rollback()
            return jsonify({'code': 500, 'message': '进度上报失败，请稍后重试'}), 500

@progress_bp.route('/progress/<int:progress_id>', methods=['GET', 'PUT', 'DELETE'])
@jwt_required()
def progress_detail(progress_id):
    """进度详情"""
    current_user = get_jwt_identity()
    
    # 查找进度
    progress = Progress.query.get(progress_id)
    if not progress:
        return jsonify({'code': 404, 'message': '进度记录不存在'}), 404
    
    # 验证权限
    if current_user['role'] != 'admin' and progress.user.username != current_user['username']:
        return jsonify({'code': 403, 'message': '权限不足'}), 403
    
    if request.method == 'GET':
        # 获取进度详情
        return jsonify({
            'code': 200,
            'data': {
                'id': progress.id,
                'task_id': progress.task.id,
                'task_name': progress.task.name,
                'user_id': progress.user.id,
                'username': progress.user.username,
                'status': progress.status,
                'percentage': progress.percentage,
                'remark': progress.remark,
                'submitted_at': progress.submitted_at.strftime('%Y-%m-%d %H:%M:%S')
            }
        }), 200
    
    elif request.method == 'PUT':
        # 更新进度
        data = request.get_json()
        if not data:
            return jsonify({'code': 400, 'message': '请提供更新信息'}), 400
        
        status = data.get('status')
        percentage = data.get('percentage')
        remark = data.get('remark')
        
        if status:
            progress.status = status
        if percentage is not None:
            # 验证百分比范围
            if percentage < 0 or percentage > 100:
                return jsonify({'code': 400, 'message': '进度百分比必须在0-100之间'}), 400
            progress.percentage = percentage
        if remark is not None:
            progress.remark = remark
        
        try:
            db.session.commit()
            return jsonify({'code': 200, 'message': '进度更新成功'}), 200
        except Exception as e:
            db.session.rollback()
            return jsonify({'code': 500, 'message': '进度更新失败，请稍后重试'}), 500
    
    elif request.method == 'DELETE':
        # 删除进度
        try:
            db.session.delete(progress)
            db.session.commit()
            return jsonify({'code': 200, 'message': '进度删除成功'}), 200
        except Exception as e:
            db.session.rollback()
            return jsonify({'code': 500, 'message': '进度删除失败，请稍后重试'}), 500
