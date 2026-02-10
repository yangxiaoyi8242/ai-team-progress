import requests
from flask import current_app

class LLMClient:
    """大模型客户端"""
    
    def __init__(self):
        self.api_key = current_app.config['LLM_API_KEY']
        self.api_url = current_app.config['LLM_API_URL']
        self.model = current_app.config['LLM_MODEL']
    
    def generate_summary(self, summary_data):
        """生成每日汇总"""
        # 构建提示词
        prompt = self._build_prompt(summary_data)
        
        # 调用大模型API
        response = self._call_llm_api(prompt)
        
        return response
    
    def _build_prompt(self, summary_data):
        """构建提示词"""
        date = summary_data['date']
        tasks = summary_data['tasks']
        submitted_users = summary_data['submitted_users']
        unsubmitted_users = summary_data['unsubmitted_users']
        members_progress = summary_data['members_progress']
        
        prompt = f"【{date}进度汇总】\n"
        prompt += "本周任务：\n"
        
        for i, task in enumerate(tasks, 1):
            task_type = "事项性" if task['type'] == 'item' else "成果性"
            prompt += f"{i}.{task_type}-{task['name']}（负责人：{task['leader']}）\n"
        
        prompt += "\n已提交进度："
        prompt += "、".join(submitted_users) if submitted_users else "无"
        prompt += "\n"
        
        prompt += "未提交进度："
        prompt += "、".join(unsubmitted_users) if unsubmitted_users else "无"
        prompt += "\n"
        
        prompt += "\n各成员任务进度：\n"
        for member in members_progress:
            prompt += f"{member['username']}进度：\n"
            for task in member['tasks']:
                status_text = "已完成" if task['status'] == 'completed' else "进行中" if task['status'] == 'in_progress' else "未开始"
                if task['type'] == 'result':
                    prompt += f"- 任务{task['id']}：{status_text}，{task['percentage']}%"
                    if task['latest_file']:
                        prompt += f"（上传{task['latest_file']['filename']} {task['latest_file']['version']}）"
                    prompt += "\n"
                else:
                    prompt += f"- 任务{task['id']}：{status_text}"
                    if task['remark']:
                        prompt += f"（{task['remark']}）"
                    prompt += "\n"
        
        prompt += "\n请根据以上信息，生成一份简洁明了的每日进度汇总报告，包括：\n"
        prompt += "1. 整体进度情况\n"
        prompt += "2. 各成员的具体进度\n"
        prompt += "3. 需要关注的问题\n"
        prompt += "4. 建议的下一步行动\n"
        
        return prompt
    
    def _call_llm_api(self, prompt):
        """调用大模型API"""
        # 这里使用通用的API调用格式，实际应用中需要根据具体的大模型API进行调整
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.api_key}'
        }
        
        data = {
            'model': self.model,
            'messages': [
                {
                    'role': 'system',
                    'content': '你是一个专业的项目管理助手，负责生成每日项目进度汇总报告。请根据提供的结构化数据，生成一份简洁明了、专业规范的汇总报告。'
                },
                {
                    'role': 'user',
                    'content': prompt
                }
            ],
            'temperature': 0.3,
            'max_tokens': 1000
        }
        
        try:
            response = requests.post(self.api_url, headers=headers, json=data)
            response.raise_for_status()
            result = response.json()
            
            # 提取生成的内容
            if result.get('choices'):
                return result['choices'][0]['message']['content']
            else:
                return "生成汇总失败"
        except Exception as e:
            # 当API调用失败时，返回一个默认的汇总格式
            return f"【{prompt.split('】')[0]}】\n生成汇总时遇到错误：{str(e)}"
