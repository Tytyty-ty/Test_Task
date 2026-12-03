export type TaskStatus = | 'pending' | 'running' | 'completed' | 'failed' | 'expired';

export interface Task {
    id: number;
    model: string;
    start_at: string;
    end_at: string;
    timezone: string;
    status: TaskStatus;
    attempts: number;
    captcha_attempts: number;
    proxy_index: number;
    error_reason: string;
    created_at: string;
    started_at: string | null;
    finished_at: string | null;
}

export interface TaskCreatePayload {
    model: string;
    start_at: string;
    end_at: string;
    timezone: string;
}