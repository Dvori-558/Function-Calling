from typing import Dict, List, Any
class TodoService:
    def __init__(self):
        self.tasks: Dict[int, Dict[str, Any]] = {}
        self.next_id: int = 1

    def get_tasks(self):
        return list(self.tasks.values())

    def add_task(self, title: str) -> Dict[str, Any]:
        new_task = {
            "id": self.next_id,
            "title": title,
            "completed": False
        }
        self.tasks[self.next_id] = new_task
        self.next_id += 1
        return new_task

    def update_task(self, task_id: int, new_title: str) -> str:
        if task_id in self.tasks:
            self.tasks[task_id]["title"] = new_title
            return f'Task {task_id} updated to "{new_title}".'
        return 'Task not found.'


    def toggle_completed(self, task_id: int) -> str:
        if task_id in self.tasks:
            current_status = self.tasks[task_id]["completed"]
            self.tasks[task_id]["completed"] = not current_status
            status_str = "completed" if not current_status else "pending"
            return f'Task {task_id} marked as {status_str}.'
        return 'Task not found.'
    def delete_task(self, task_id: int) -> str:
        if task_id in self.tasks:
            removed_task = self.tasks.pop(task_id)
            self.next_id -= 1
            return f'Task "{removed_task["title"]}" deleted.'
        return 'Task not found.'