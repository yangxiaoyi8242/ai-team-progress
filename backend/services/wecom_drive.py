import os
import requests
from flask import current_app

class WecomDriveService:
    """企业微信盘服务"""
    
    def __init__(self):
        self.corp_id = current_app.config['WECOM_CORP_ID']
        self.app_secret = current_app.config['WECOM_APP_SECRET']
        self.root_folder = current_app.config['WECOM_DRIVE_ROOT_FOLDER']
        self.weekly_folder = current_app.config['WECOM_DRIVE_WEEKLY_FOLDER']
        self.token = None
    
    def get_access_token(self):
        """获取访问令牌"""
        if not self.token:
            url = f"https://qyapi.weixin.qq.com/cgi-bin/gettoken?corpid={self.corp_id}&corpsecret={self.app_secret}"
            response = requests.get(url)
            result = response.json()
            if result.get('errcode') == 0:
                self.token = result.get('access_token')
            else:
                raise Exception(f"获取访问令牌失败：{result.get('errmsg')}")
        return self.token
    
    def create_folder(self, parent_folder_id, folder_name):
        """创建文件夹"""
        token = self.get_access_token()
        url = f"https://qyapi.weixin.qq.com/cgi-bin/drive/file/create?access_token={token}"
        
        data = {
            "parent_id": parent_folder_id,
            "name": folder_name,
            "type": "folder"
        }
        
        response = requests.post(url, json=data)
        result = response.json()
        if result.get('errcode') == 0:
            return result.get('fileid')
        else:
            raise Exception(f"创建文件夹失败：{result.get('errmsg')}")
    
    def get_folder_id(self, folder_name, parent_folder_id=None):
        """获取文件夹ID"""
        token = self.get_access_token()
        url = f"https://qyapi.weixin.qq.com/cgi-bin/drive/file/list?access_token={token}"
        
        data = {
            "parent_id": parent_folder_id,
            "type": "folder"
        }
        
        response = requests.post(url, json=data)
        result = response.json()
        if result.get('errcode') == 0:
            for item in result.get('file_list', []):
                if item.get('name') == folder_name:
                    return item.get('fileid')
        return None
    
    def init_drive_structure(self):
        """初始化企业微信盘结构"""
        # 1. 获取/创建根文件夹
        root_folder_id = self.get_folder_id(self.root_folder)
        if not root_folder_id:
            root_folder_id = self.create_folder(None, self.root_folder)
        
        # 2. 获取/创建周度任务文件夹
        weekly_folder_id = self.get_folder_id(self.weekly_folder, root_folder_id)
        if not weekly_folder_id:
            weekly_folder_id = self.create_folder(root_folder_id, self.weekly_folder)
        
        return {
            'root_folder_id': root_folder_id,
            'weekly_folder_id': weekly_folder_id
        }
    
    def get_user_folder(self, username):
        """获取用户个人文件夹"""
        # 初始化驱动器结构
        drive_structure = self.init_drive_structure()
        root_folder_id = drive_structure['root_folder_id']
        
        # 获取/创建用户个人文件夹
        user_folder_id = self.get_folder_id(username, root_folder_id)
        if not user_folder_id:
            user_folder_id = self.create_folder(root_folder_id, username)
        
        return user_folder_id
    
    def upload_file(self, file_path, filename, user_folder):
        """上传文件"""
        token = self.get_access_token()
        
        # 获取用户文件夹ID
        user_folder_id = self.get_user_folder(user_folder)
        
        # 上传文件
        url = f"https://qyapi.weixin.qq.com/cgi-bin/drive/file/upload?access_token={token}"
        
        with open(file_path, 'rb') as f:
            files = {
                'file': (filename, f)
            }
            data = {
                'parent_id': user_folder_id,
                'filename': filename
            }
            
            response = requests.post(url, files=files, data=data)
            result = response.json()
            
            if result.get('errcode') == 0:
                return result.get('fileid')
            else:
                raise Exception(f"上传文件失败：{result.get('errmsg')}")
    
    def download_file(self, file_id, filename):
        """下载文件"""
        token = self.get_access_token()
        url = f"https://qyapi.weixin.qq.com/cgi-bin/drive/file/download?access_token={token}&fileid={file_id}"
        
        response = requests.get(url)
        if response.status_code == 200:
            # 保存到临时目录
            temp_dir = os.path.join(os.path.dirname(__file__), '..', 'temp')
            if not os.path.exists(temp_dir):
                os.makedirs(temp_dir)
            
            save_path = os.path.join(temp_dir, filename)
            with open(save_path, 'wb') as f:
                f.write(response.content)
            
            return save_path
        else:
            raise Exception(f"下载文件失败：{response.status_code}")
    
    def delete_file(self, file_id):
        """删除文件"""
        token = self.get_access_token()
        url = f"https://qyapi.weixin.qq.com/cgi-bin/drive/file/delete?access_token={token}"
        
        data = {
            "fileid": file_id
        }
        
        response = requests.post(url, json=data)
        result = response.json()
        if result.get('errcode') != 0:
            raise Exception(f"删除文件失败：{result.get('errmsg')}")
