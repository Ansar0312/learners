// Where the FastAPI backend lives.
// "" = same origin (the backend serves this frontend at http://localhost:8000/).
// If you open the frontend with VS Code Live Server (port 5500), requests go to port 8000.
export const API_BASE = location.port === "5500" ? "http://127.0.0.1:8000" : "";
