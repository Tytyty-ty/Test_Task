import { useState } from 'react';
import { createTask } from '../../api/tasks';
import type { TaskCreatePayload } from '../../types/task';
import './TaskForm.css';
import type { TaskFormProps } from './TaskFormProps';

export function TaskForm({ onCreated, onCancel }: TaskFormProps) {
    const [model, setModel] = useState('');
    const [startAt, setStartAt] = useState('');
    const [endAt, setEndAt] = useState('');
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(false);

    const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;

    async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
        event.preventDefault();
        setError('');

        if (new Date(endAt) <= new Date(startAt)) {
            setError('Время окончания должно быть позже времени начала.');
            return;
        }

        const data: TaskCreatePayload = {
            model,
            start_at: startAt,
            end_at: endAt,
            timezone
        };

        try {
            setLoading(true);
            await createTask(data);
            onCreated();
        } catch (error) {
            setError(error instanceof Error ? error.message : 'Не удалось создать задачу');
        } finally {
            setLoading(false);
        }
    }

    return (
        <form className="task-form" onSubmit={handleSubmit}>
            <h2>Новая задача</h2>

            <label>Модель</label>
            <input type="text" value={model} onChange={(event) => setModel(event.target.value)} placeholder="Например, test-model" required/>

            <label>Время начала</label>
            <input type="datetime-local" value={startAt} onChange={(event) => setStartAt(event.target.value)} required/>

            <label>Время окончания</label>
            <input type="datetime-local" value={endAt} onChange={(event) => setEndAt(event.target.value)} required/>

            <label>Часовой пояс</label>
            <input type="text" value={timezone} readOnly />

            {error && <p className="form-error">{error}</p>}

            <div className="form-actions">
                <button type="button" onClick={onCancel}>Отмена</button>
                <button type="submit" disabled={loading}>
                    {loading ? 'Создание...' : 'Создать задачу'}
                </button>
            </div>
        </form>
    );
}