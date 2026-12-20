# Personal Productivity Manager

A lightweight desktop task manager built with Python, Tkinter, and SQLite. It helps you organize everyday work, set priorities and due dates, and review your progress from a simple desktop interface.

## Features

- Create, edit, complete, reopen, and delete tasks.
- Store a task title, description, category, priority, and optional due date.
- Filter tasks by status, category, and priority; search titles, descriptions, and categories.
- Keep task data between application launches with a local SQLite database.
- View total, pending, completed, and overdue task counts, plus the completion percentage.
- Validate required titles, supported priorities, and ISO-format due dates (`YYYY-MM-DD`).
- Use a clean, keyboard-friendly Tkinter interface.

## Screenshot

![Personal Productivity Manager desktop interface](screenshot.png)

## Requirements

- Python 3.10 or newer.
- Tkinter (included with most standard Python installations; some Linux distributions package it separately).
- SQLite (included with Python's `sqlite3` module).

No third-party Python packages are required.

## Run the application

1. Clone or download this repository.
2. Open a terminal in the project directory.
3. Run:

   ```bash
   python main.py
   ```

The application creates `tasks.db` in the project directory the first time it runs. This database is intentionally excluded from version control so your personal tasks are not published.

## Use the application

- Select **Add task** to create a task. A title is required; the other fields are optional.
- Use the filters and search field to narrow the task list.
- Double-click a task or select it and choose **Edit** to change its details.
- Select **Complete** to mark a task finished, or **Mark pending** to reopen it.
- Select **Delete** to remove a task after confirming the action.
- Review the summary row for task counts and completion progress.

Due dates must use `YYYY-MM-DD`, for example `2026-12-25`. A task is counted as overdue when it is pending and its due date is earlier than the computer's current local date.

## Project structure

```text
personal-productivity-manager/
├── app.py                 # Tkinter user interface
├── database.py            # SQLite storage, validation, filtering, summaries
├── main.py                # Application entry point
├── tests/
│   └── test_database.py   # Automated database and task-logic tests
├── .gitignore
└── README.md
```

## Run the tests

From the project directory:

```bash
python -m unittest discover -s tests -v
```

The tests use temporary SQLite databases and do not modify your personal `tasks.db` file.

## Design notes

The interface and persistence layer are separated: `app.py` handles windows, widgets, and user interactions, while `database.py` owns validation and database operations. SQLite parameters are bound separately from SQL statements to avoid building queries from raw user input. Each database operation uses a short-lived connection, and the task list is refreshed after changes.

## Limitations

- This is a local, single-user desktop application; it does not synchronize tasks between devices.
- There are no notifications or recurring tasks.
- Task data is stored in a local SQLite file. Back it up if it contains information you need to keep.
- The overdue count uses the computer's local date.
- The interface requires a graphical desktop session.

## Possible future improvements

- Add recurring tasks and reminders.
- Add task export/import and database backup tools.
- Add configurable themes and keyboard shortcuts.
- Add charts or a weekly progress view.

## License

No license has been selected yet. All rights remain with the author unless a license is added.
