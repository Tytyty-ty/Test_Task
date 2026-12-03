import type { Task, TaskCreatePayload } from '../types/task';

async function handleResponse<T>(response: Response): Promise<T> {
    if (!response.ok) {
        const error = await response.json().catch(() => null);
        const message = error?.detail || (error && JSON.stringify(error) !== 'null' ? JSON.stringify(error) : null) ||
            `Ошибка сервера: ${response.status}`;
        throw new Error(message);
    }

    return response.json() as Promise<T>;
}

export async function getTasks(): Promise<Task[]> {
    const response = await fetch('/api/tasks/');
    return handleResponse<Task[]>(response);
}

export async function createTask(
    data: TaskCreatePayload): Promise<Task> {
    const response = await fetch('/api/tasks/', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(data)
    });

    return handleResponse<Task>(response);
}