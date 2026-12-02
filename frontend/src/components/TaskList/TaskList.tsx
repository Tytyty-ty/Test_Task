import './TaskList.css';
import type { TaskListProps } from './TaskListProps';

const statusLabels: Record<string, string> = {
    pending: 'Ожидает',
    running: 'Выполняется',
    completed: 'Завершена',
    failed: 'Ошибка',
    expired: 'Истекла'
};

export function TaskList({ tasks }: TaskListProps) {
    if (tasks.length === 0) {
        return <p>Задач пока нет.</p>;
    }

    return (
        <table className="task-table">
            <thead>
                <tr>
                    <th>ID</th>
                    <th>Модель</th>
                    <th>Начало</th>
                    <th>Окончание</th>
                    <th>Статус</th>
                    <th>Попытки</th>
                </tr>
            </thead>

            <tbody>
                {tasks.map((task) => (
                    <tr key={task.id}>
                        <td>{task.id}</td>
                        <td>{task.model}</td>
                        <td>{new Date(task.start_at).toLocaleString('ru-RU')}</td>
                        <td>{new Date(task.end_at).toLocaleString('ru-RU')}</td>
                        <td>{statusLabels[task.status] || task.status}</td>
                        <td>{task.attempts}</td>
                    </tr>
                ))}
            </tbody>
        </table>
    );
}