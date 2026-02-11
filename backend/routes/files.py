import os
from datetime import datetime
from flask import Blueprint, request, jsonify, render_template, send_file, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from backend.models import db, File, Task, User
from backend.services.wecom_drive import WecomDriveService

# 创建蓝图
files_bp = Blueprint('files', __name__)

@files_bp.route('/admin/files', methods=['GET'])
def admin_files():
    """管理员查看所有文件"""
    # 暂时不要求JWT验证
    current_user = {'role': 'admin', 'username': 'admin'}
    
    # 在应用上下文中执行数据库操作
    with current_app.app_context():
        # 获取所有文件
        files = File.query.all()
        files_list = []
        for file in files:
            files_list.append({
                'id': file.id,
                'task_id': file.task.id,
                'task_name': file.task.name,
                'user_id': file.user.id,
                'username': file.user.username,
                'filename': file.filename,
                'version': file.version,
                'file_path': file.file_path,
                'wecom_file_id': file.wecom_file_id,
                'uploader': file.uploader,
                'upload_time': file.upload_time.strftime('%Y-%m-%d %H:%M:%S'),
                'version_remark': file.version_remark
            })
    
    return render_template('admin/files.html', files=files_list, current_user=current_user)

@files_bp.route('/member/files', methods=['GET', 'POST'])
@jwt_required()
def member_files():
    """成员文件管理"""
    current_user = get_jwt_identity()
    
    if request.method == 'GET':
        # 获取当前用户的所有文件
        user = User.query.filter_by(username=current_user['username']).first()
        files = File.query.filter_by(user_id=user.id).all()
        
        files_list = []
        for file in files:
            files_list.append({
                'id': file.id,
                'task_id': file.task.id,
                'task_name': file.task.name,
                'filename': file.filename,
                'version': file.version,
                'file_path': file.file_path,
                'wecom_file_id': file.wecom_file_id,
                'uploader': file.uploader,
                'upload_time': file.upload_time.strftime('%Y-%m-%d %H:%M:%S'),
                'version_remark': file.version_remark
            })
        
        return render_template('member/files.html', files=files_list, current_user=current_user)
    
    elif request.method == 'POST':
        # 上传文件
        task_id = request.form.get('task_id')
        version_remark = request.form.get('version_remark')
        file = request.files.get('file')
        
        if not task_id or not file:
            return jsonify({'code': 400, 'message': '任务ID和文件不能为空'}), 400
        
        # 查找任务
        task = Task.query.get(task_id)
        if not task:
            return jsonify({'code': 404, 'message': '任务不存在'}), 404
        
        # 验证任务负责人
        if task.leader != current_user['username']:
            return jsonify({'code': 403, 'message': '您不是该任务的负责人'}), 403
        
        # 验证任务类型
        if task.type != 'result':
            return jsonify({'code': 400, 'message': '只有成果性任务才能上传文件'}), 400
        
        # 生成文件名
        filename = file.filename
        file_ext = os.path.splitext(filename)[1]
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        save_filename = f"{task.id}_{current_user['username']}_{timestamp}{file_ext}"
        
        # 保存文件到本地临时目录
        temp_dir = os.path.join(os.path.dirname(__file__), '..', 'temp')
        if not os.path.exists(temp_dir):
            os.makedirs(temp_dir)
        
        save_path = os.path.join(temp_dir, save_filename)
        file.save(save_path)
        
        # 计算版本号
        # 获取该任务的所有文件版本
        task_files = File.query.filter_by(task_id=task_id, user_id=current_user['id']).all()
        version = f"v{len(task_files) + 1}.0"
        
        try:
            # 上传到企业微信盘
            wecom_drive = WecomDriveService()
            wecom_file_id = wecom_drive.upload_file(
                file_path=save_path,
                filename=filename,
                user_folder=current_user['username']
            )
            
            # 创建文件记录
            new_file = File(
                task_id=task_id,
                user_id=current_user['id'],
                filename=filename,
                version=version,
                file_path=save_path,
                wecom_file_id=wecom_file_id,
                uploader=current_user['username'],
                version_remark=version_remark
            )
            
            db.session.add(new_file)
            db.session.commit()
            
            # 删除本地临时文件
            if os.path.exists(save_path):
                os.remove(save_path)
            
            return jsonify({'code': 201, 'message': '文件上传成功'}), 201
        except Exception as e:
            db.session.rollback()
            # 删除本地临时文件
            if os.path.exists(save_path):
                os.remove(save_path)
            return jsonify({'code': 500, 'message': f'文件上传失败：{str(e)}'}), 500

@files_bp.route('/files/<int:file_id>', methods=['GET', 'DELETE'])
@jwt_required()
def file_detail(file_id):
    """文件详情"""
    current_user = get_jwt_identity()
    
    # 查找文件
    file = File.query.get(file_id)
    if not file:
        return jsonify({'code': 404, 'message': '文件不存在'}), 404
    
    # 验证权限
    if current_user['role'] != 'admin' and file.user.username != current_user['username']:
        return jsonify({'code': 403, 'message': '权限不足'}), 403
    
    if request.method == 'GET':
        # 下载文件
        try:
            wecom_drive = WecomDriveService()
            download_path = wecom_drive.download_file(file.wecom_file_id, file.filename)
            return send_file(download_path, as_attachment=True, attachment_filename=file.filename)
        except Exception as e:
            return jsonify({'code': 500, 'message': f'文件下载失败：{str(e)}'}), 500
    
    elif request.method == 'DELETE':
        # 删除文件
        try:
            # 从企业微信盘删除
            wecom_drive = WecomDriveService()
            wecom_drive.delete_file(file.wecom_file_id)
            
            # 删除本地文件
            if os.path.exists(file.file_path):
                os.remove(file.file_path)
            
            # 删除数据库记录
            db.session.delete(file)
            db.session.commit()
            
            return jsonify({'code': 200, 'message': '文件删除成功'}), 200
        except Exception as e:
            db.session.rollback()
            return jsonify({'code': 500, 'message': f'文件删除失败：{str(e)}'}), 500

@files_bp.route('/tasks/<int:task_id>/files', methods=['GET'])
@jwt_required()
def task_files(task_id):
    """获取任务的所有文件版本"""
    current_user = get_jwt_identity()
    
    # 查找任务
    task = Task.query.get(task_id)
    if not task:
        return jsonify({'code': 404, 'message': '任务不存在'}), 404
    
    # 验证权限
    if task.leader != current_user['username'] and current_user['role'] != 'admin':
        return jsonify({'code': 403, 'message': '权限不足'}), 403
    
    # 获取任务的所有文件
    files = File.query.filter_by(task_id=task_id).order_by(File.upload_time.desc()).all()
    
    files_list = []
    for file in files:
        files_list.append({
            'id': file.id,
            'filename': file.filename,
            'version': file.version,
            'file_path': file.file_path,
            'wecom_file_id': file.wecom_file_id,
            'uploader': file.uploader,
            'upload_time': file.upload_time.strftime('%Y-%m-%d %H:%M:%S'),
            'version_remark': file.version_remark
        })
    
    return jsonify({'code': 200, 'data': files_list}), 200
