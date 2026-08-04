"""Background job dispatch abstraction.

Application services enqueue work through `TaskQueuePort` by task name rather
than importing Celery task functions directly. This keeps `app.services` free
of a dependency on `app.worker`, avoiding a circular import between the two
(the worker's task implementations call back into `app.services`).
"""

from abc import ABC, abstractmethod


class TaskQueuePort(ABC):
    @abstractmethod
    def enqueue_document_processing(self, *, document_id: str, job_id: str) -> str:
        """Schedule background processing for a document; returns a task id."""


class CeleryTaskQueue(TaskQueuePort):
    def enqueue_document_processing(self, *, document_id: str, job_id: str) -> str:
        from app.worker.celery_app import celery_app

        result = celery_app.send_task(
            "app.worker.tasks.process_document",
            args=[document_id, job_id],
        )
        return result.id


def get_task_queue() -> TaskQueuePort:
    return CeleryTaskQueue()
