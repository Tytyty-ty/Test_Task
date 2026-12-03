import './Header.css';
import type { HeaderProps } from './HeaderProps';

export function Header({ title, description }: HeaderProps) {
    return (
        <header className="header">
            <div><h1>{title}</h1><p>{description}</p></div>
            <div className="header-indicator">
                <span className="indicator-dot"/>API подключен</div>
        </header>
    );
}
