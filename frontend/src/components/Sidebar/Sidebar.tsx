import './Sidebar.css';
import type { SidebarProps } from './SidebarProps';

export function Sidebar({ activeFilter, onFilterChange }: SidebarProps) {
    return (
        <aside className="sidebar">
            <div className="sidebar-section">
                <span className="sidebar-label">WORKSPACE</span>

                <nav className="sidebar-nav">
                    <button className={`sidebar-link ${activeFilter === 'all' ? 'active' : ''}`} onClick={() => onFilterChange('all')}>
                        <span className="sidebar-icon">▦</span>Все задачи
                    </button>

                    <button className={`sidebar-link ${activeFilter === 'running' ? 'active' : ''}`} onClick={() => onFilterChange('running')}>
                        <span className="sidebar-icon">◷</span>Выполняются
                    </button>

                    <button className={`sidebar-link ${activeFilter === 'completed' ? 'active' : ''}`} onClick={() => onFilterChange('completed')}>
                        <span className="sidebar-icon">◉</span>Завершённые
                    </button>
                </nav>
            </div>
        </aside>
    );
}