import { useEffect, useState } from 'react';
import { Sidebar } from './components/Sidebar/Sidebar';
import { Header } from './components/Header/Header';
import { TaskForm } from './components/TaskForm/TaskForm';
import { TaskList } from './components/TaskList/TaskList';
import { getTasks } from './api/tasks';
import type { Task } from './types/task';
import './App.css';

function App() {
    const [tasks, setTasks] = useState<Task[]>([]);
    const [activeFilter, setActiveFilter] = useState('all');
    const [showForm, setShowForm] = useState(false);
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(true);

    async function loadTasks() {
        try {
            setError('');
            const data = await getTasks();
            setTasks(data);
        } catch (error) {
            setError(error instanceof Error ? error.message : 'Не удалось загрузить задачи');
        } finally {
            setLoading(false);
        }
    }

    useEffect(() => {
        loadTasks();
    }, []);

    const filteredTasks = tasks.filter((task) => {
        if (activeFilter === 'running') {
            return task.status === 'running';
        }

        if (activeFilter === 'completed') {
            return ['completed', 'failed', 'expired'].includes(task.status);
        }

        return true;
    });

    return (
        <div className="app-layout">
            <Sidebar activeFilter={activeFilter} onFilterChange={setActiveFilter} />

            <main className="main-content">
                <Header title="Все задачи" description="Управление задачами и расписанием выполнения"/>

                <div className="tasks-header">
                    <h2>{activeFilter === 'all' ? 'Все задачи' : activeFilter === 'running' ? 'Выполняются' : 'Завершённые'}</h2>

                    <button onClick={() => setShowForm(!showForm)}>
                        {showForm ? 'Закрыть' : '+ Создать задачу'}
                    </button>
                </div>

                {showForm && (
                    <TaskForm
                        onCreated={() => {setShowForm(false);
                            loadTasks();
                        }}
                        onCancel={() => setShowForm(false)}
                    />
                )}
                {error && <p className="form-error">{error}</p>}
                {loading ? (
                    <p>Загрузка задач...</p>
                ) : (
                    <TaskList tasks={filteredTasks} />
                )}
            </main>
        </div>
    );
}

export default App;