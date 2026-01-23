import tkinter as tk
from tkinter import ttk, messagebox

from scenarios import seed_world, generate_tickets
import engine


class HelpdeskApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Helpdesk Simulator")
        self.geometry("1300x800")

        # Configure modern styling
        self._configure_styles()

        self.world = seed_world()
        self.world.tickets = generate_tickets(self.world, count=6)
        self.selected_ticket = None

        self._build_ui()
        self._refresh_ticket_tree()
        self._update_status()

    def _configure_styles(self):
        """Configure modern styling for the application."""
        style = ttk.Style()

        # Color scheme
        self.bg_color = "#f8f9fa"
        self.fg_color = "#212529"
        self.accent_color = "#007bff"
        self.secondary_color = "#6c757d"
        self.success_color = "#28a745"
        self.warning_color = "#ffc107"
        self.danger_color = "#dc3545"
        self.light_bg = "#ffffff"
        self.border_color = "#dee2e6"

        # Configure main window
        self.configure(bg=self.bg_color)

        # Configure ttk styles
        style.configure("TFrame", background=self.bg_color)
        style.configure("TLabel", background=self.bg_color, foreground=self.fg_color, font=("Segoe UI", 10))
        style.configure("TButton", font=("Segoe UI", 9, "bold"), padding=(10, 5))
        style.configure("TEntry", font=("Consolas", 10), padding=(5, 3))

        # Treeview styling
        style.configure("Treeview",
                       background=self.light_bg,
                       foreground=self.fg_color,
                       fieldbackground=self.light_bg,
                       font=("Segoe UI", 9),
                       rowheight=25)
        style.configure("Treeview.Heading",
                       background=self.accent_color,
                       foreground="white",
                       font=("Segoe UI", 9, "bold"),
                       padding=(5, 5))
        style.map("Treeview.Heading", background=[("active", self.accent_color)])

        # Notebook styling
        style.configure("TNotebook", background=self.bg_color, borderwidth=0)
        style.configure("TNotebook.Tab",
                       background=self.light_bg,
                       foreground=self.secondary_color,
                       font=("Segoe UI", 9, "bold"),
                       padding=(15, 8))
        style.map("TNotebook.Tab",
                 background=[("selected", self.accent_color)],
                 foreground=[("selected", "white")])

        # Status bar styling
        style.configure("Status.TLabel",
                       background="#e9ecef",
                       foreground=self.secondary_color,
                       font=("Segoe UI", 9),
                       padding=(15, 8))

    def _build_ui(self):
        """Build the modern UI with improved styling and layout."""
        # Main layout with better padding and spacing
        main = ttk.Frame(self, padding=15)
        main.pack(fill="both", expand=True)

        main.columnconfigure(0, weight=1)
        main.columnconfigure(1, weight=3)
        main.rowconfigure(0, weight=1)
        main.rowconfigure(1, weight=0)

        # Left panel: Ticket Treeview with modern card-like design
        left_card = ttk.Frame(main, relief="solid", borderwidth=1)
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 15))
        left_card.rowconfigure(1, weight=1)
        left_card.columnconfigure(0, weight=1)

        # Header with icon-like styling
        header_frame = ttk.Frame(left_card)
        header_frame.grid(row=0, column=0, sticky="ew", padx=15, pady=(15, 10))
        header_frame.columnconfigure(1, weight=1)

        ttk.Label(header_frame, text="🎫", font=("Segoe UI", 16)).grid(row=0, column=0, sticky="w")
        ttk.Label(header_frame, text="Tickets", font=("Segoe UI", 16, "bold")).grid(row=0, column=1, sticky="w", padx=(8, 0))

        # Treeview with improved styling
        tree_frame = ttk.Frame(left_card)
        tree_frame.grid(row=1, column=0, sticky="nsew", padx=15, pady=(0, 15))
        tree_frame.rowconfigure(0, weight=1)
        tree_frame.columnconfigure(0, weight=1)

        self.ticket_tree = ttk.Treeview(tree_frame, columns=("ID", "Title", "User", "Computer", "Status"),
                                       show="headings", height=25)
        self.ticket_tree.grid(row=0, column=0, sticky="nsew")

        # Configure columns with better widths
        self.ticket_tree.heading("ID", text="ID")
        self.ticket_tree.heading("Title", text="Title")
        self.ticket_tree.heading("User", text="User")
        self.ticket_tree.heading("Computer", text="Computer")
        self.ticket_tree.heading("Status", text="Status")

        self.ticket_tree.column("ID", width=60, minwidth=50, anchor="center")
        self.ticket_tree.column("Title", width=250, minwidth=200)
        self.ticket_tree.column("User", width=100, minwidth=80, anchor="center")
        self.ticket_tree.column("Computer", width=120, minwidth=100, anchor="center")
        self.ticket_tree.column("Status", width=100, minwidth=80, anchor="center")

        self.ticket_tree.bind("<<TreeviewSelect>>", self._on_ticket_select)

        # Add alternating row colors
        self.ticket_tree.tag_configure("evenrow", background="#f8f9fa")
        self.ticket_tree.tag_configure("oddrow", background="white")

        # Right panel: Tabbed workspace
        right_card = ttk.Frame(main, relief="solid", borderwidth=1)
        right_card.grid(row=0, column=1, sticky="nsew")
        right_card.rowconfigure(0, weight=1)
        right_card.columnconfigure(0, weight=1)

        self.notebook = ttk.Notebook(right_card)
        self.notebook.grid(row=0, column=0, sticky="nsew")

        # Create tabs with improved styling
        self._create_ticket_tab()
        self._create_work_notes_tab()
        self._create_resolution_tab()
        self._create_activity_tab()

        # Bottom command panel with modern design
        command_card = ttk.Frame(main, relief="solid", borderwidth=1)
        command_card.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(15, 0))
        command_card.columnconfigure(1, weight=1)

        # Command input section
        cmd_frame = ttk.Frame(command_card)
        cmd_frame.grid(row=0, column=0, columnspan=5, sticky="ew", padx=15, pady=15)
        cmd_frame.columnconfigure(1, weight=1)

        ttk.Label(cmd_frame, text="💻", font=("Segoe UI", 12)).grid(row=0, column=0, sticky="w")
        ttk.Label(cmd_frame, text="Command:", font=("Segoe UI", 11, "bold")).grid(row=0, column=1, sticky="w", padx=(5, 10))

        self.command_entry = ttk.Entry(cmd_frame, font=("Consolas", 10))
        self.command_entry.grid(row=0, column=2, sticky="ew", padx=(0, 15))
        self.command_entry.bind("<Return>", self._execute_command)
        self.command_entry.bind("<Up>", self._command_history_up)
        self.command_entry.bind("<Down>", self._command_history_down)

        # Command history
        self.command_history = []
        self.history_index = -1

        # Action buttons with better styling
        button_frame = ttk.Frame(command_card)
        button_frame.grid(row=1, column=0, columnspan=5, sticky="ew", padx=15, pady=(0, 15))

        ttk.Button(button_frame, text="▶ Execute", command=self._execute_command).grid(row=0, column=0, padx=(0, 10))
        ttk.Button(button_frame, text="✅ Mark Resolved", command=self._mark_resolved).grid(row=0, column=1, padx=(0, 10))
        ttk.Button(button_frame, text="🔄 New Tickets", command=self._new_tickets).grid(row=0, column=2)

        # Modern status bar
        self.status = ttk.Label(self, text="", style="Status.TLabel", anchor="w")
        self.status.pack(side="bottom", fill="x")

    def _create_ticket_tab(self):
        """Create the ticket details tab with modern styling."""
        self.ticket_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.ticket_frame, text=" 📋 Ticket Details")
        self.ticket_frame.rowconfigure(0, weight=1)
        self.ticket_frame.columnconfigure(0, weight=1)

        self.ticket_text = tk.Text(self.ticket_frame, wrap="word", state="disabled",
                                  font=("Segoe UI", 10), padx=10, pady=10,
                                  bg=self.light_bg, fg=self.fg_color, relief="flat",
                                  selectbackground=self.accent_color, selectforeground="white")
        self.ticket_text.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)

    def _create_work_notes_tab(self):
        """Create the work notes tab."""
        self.work_notes_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.work_notes_frame, text=" 📝 Work Notes")
        self.work_notes_frame.rowconfigure(0, weight=1)
        self.work_notes_frame.columnconfigure(0, weight=1)

        self.work_notes_text = tk.Text(self.work_notes_frame, wrap="word",
                                      font=("Segoe UI", 10), padx=10, pady=10,
                                      bg=self.light_bg, fg=self.fg_color, relief="flat",
                                      selectbackground=self.accent_color, selectforeground="white",
                                      insertbackground=self.accent_color)
        self.work_notes_text.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        self.work_notes_text.bind("<KeyRelease>", self._on_work_notes_change)

    def _create_resolution_tab(self):
        """Create the resolution tab."""
        self.resolution_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.resolution_frame, text=" 🎯 Resolution")
        self.resolution_frame.rowconfigure(0, weight=1)
        self.resolution_frame.columnconfigure(0, weight=1)

        self.resolution_text = tk.Text(self.resolution_frame, wrap="word",
                                      font=("Segoe UI", 10), padx=10, pady=10,
                                      bg=self.light_bg, fg=self.fg_color, relief="flat",
                                      selectbackground=self.accent_color, selectforeground="white",
                                      insertbackground=self.accent_color)
        self.resolution_text.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        self.resolution_text.bind("<KeyRelease>", self._on_resolution_change)

    def _create_activity_tab(self):
        """Create the activity log tab."""
        self.activity_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.activity_frame, text=" 📊 Activity Log")
        self.activity_frame.rowconfigure(0, weight=1)
        self.activity_frame.columnconfigure(0, weight=1)

        self.activity_text = tk.Text(self.activity_frame, wrap="word", state="disabled",
                                    font=("Consolas", 9), padx=10, pady=10,
                                    bg="#f8f9fa", fg=self.fg_color, relief="flat",
                                    selectbackground=self.accent_color, selectforeground="white")
        self.activity_text.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)

    def _get_selected_ticket(self):
        selection = self.ticket_tree.selection()
        if not selection:
            return None
        item = selection[0]
        ticket_id = int(self.ticket_tree.item(item, "values")[0])
        for t in self.world.tickets:
            if t.id == ticket_id:
                return t
        return None

    def _on_ticket_select(self, event):
        ticket = self._get_selected_ticket()
        if ticket:
            self.selected_ticket = ticket
            self._render_ticket_details()
            self._render_work_notes()
            self._render_resolution()
            self._render_activity_log()

    def _refresh_ticket_tree(self):
        """Refresh the ticket tree with modern styling and status indicators."""
        # Clear existing items
        for item in self.ticket_tree.get_children():
            self.ticket_tree.delete(item)

        # Add tickets with alternating row colors and status styling
        for i, t in enumerate(self.world.tickets):
            status = "✅ Resolved" if t.resolved else "🟡 Open"
            tag = "evenrow" if i % 2 == 0 else "oddrow"
            self.ticket_tree.insert("", "end", values=(f"#{t.id}", t.title, t.user, t.computer, status), tags=(tag,))

    def _render_ticket_details(self):
        """Render the ticket tab with modern formatting and visual hierarchy."""
        if not self.selected_ticket:
            return

        t = self.selected_ticket
        u = self.world.users[t.user]

        # Header with status indicator
        status_emoji = "✅" if t.resolved else "🟡"
        status_color = "Resolved" if t.resolved else "Open"

        text = f"{status_emoji} TICKET #{t.id}\n"
        text += "=" * 50 + "\n\n"
        text += f"📋 Title: {t.title}\n"
        text += f"🏷️ Category: {t.category}\n"
        text += f"👤 User: {t.user} ({u.department})\n"
        text += f"🖥️ Computer: {t.computer}\n\n"

        text += "📝 DESCRIPTION:\n"
        text += "-" * 30 + "\n"
        text += f"{t.notes}\n\n"

        text += f"📊 Status: {status_color}"

        self.ticket_text.configure(state="normal")
        self.ticket_text.delete("1.0", tk.END)
        self.ticket_text.insert("1.0", text)
        self.ticket_text.configure(state="disabled")

    def _render_work_notes(self):
        """Render the work notes tab."""
        if not self.selected_ticket:
            return

        self.work_notes_text.delete("1.0", tk.END)
        self.work_notes_text.insert("1.0", self.selected_ticket.work_notes)

    def _render_resolution(self):
        """Render the resolution tab."""
        if not self.selected_ticket:
            return

        self.resolution_text.delete("1.0", tk.END)
        self.resolution_text.insert("1.0", self.selected_ticket.resolution)

    def _render_activity_log(self):
        """Render the activity log with modern formatting."""
        if not self.selected_ticket:
            return

        self.activity_text.configure(state="normal")
        self.activity_text.delete("1.0", tk.END)

        if self.selected_ticket.activity_log:
            header = "📊 ACTIVITY LOG\n" + "=" * 50 + "\n\n"
            log_entries = "\n".join(self.selected_ticket.activity_log)
            self.activity_text.insert("1.0", header + log_entries)
        else:
            self.activity_text.insert("1.0", "📊 ACTIVITY LOG\n" + "=" * 50 + "\n\nNo activity recorded yet.\n\n💡 Use commands to investigate and resolve tickets!")

        self.activity_text.configure(state="disabled")

    def _on_work_notes_change(self, event):
        """Update work notes when user types."""
        if self.selected_ticket:
            self.selected_ticket.work_notes = self.work_notes_text.get("1.0", tk.END).strip()

    def _on_resolution_change(self, event):
        """Update resolution when user types."""
        if self.selected_ticket:
            self.selected_ticket.resolution = self.resolution_text.get("1.0", tk.END).strip()

    def _update_status(self):
        """Update the status bar with modern formatting."""
        resolved_count = sum(1 for t in self.world.tickets if t.resolved)
        total_count = len(self.world.tickets)
        open_count = total_count - resolved_count

        status_text = f"🎫 Tickets: {resolved_count} resolved, {open_count} open"
        if self.selected_ticket:
            status_indicator = "✅" if self.selected_ticket.resolved else "🟡"
            status_text += f"  |  {status_indicator} Selected: #{self.selected_ticket.id}"

        self.status.config(text=status_text)

    def _ensure_ticket_selected(self):
        if not self.selected_ticket:
            messagebox.showinfo("Select a ticket", "Select a ticket from the tree first.")
            return None
        return self.selected_ticket

    def _execute_command(self, event=None):
        """Execute the command with modern feedback."""
        ticket = self._ensure_ticket_selected()
        if not ticket:
            return

        command = self.command_entry.get().strip()
        if not command:
            return

        # Add to command history
        if command not in self.command_history:
            self.command_history.append(command)
        self.history_index = -1

        # Execute command
        result = engine.execute_command(self.world, ticket, command)

        # Add command to activity log
        engine.log_activity(ticket, f"Command executed: {command}")
        engine.log_activity(ticket, f"Result: {result}")

        # Show brief feedback in status bar
        self._show_temporary_status(f"Command executed: {result}", 3000)

        # Clear command entry
        self.command_entry.delete(0, tk.END)

        # Refresh displays
        self._refresh_ticket_tree()
        self._render_ticket_details()
        self._render_activity_log()
        self._update_status()

    def _command_history_up(self, event=None):
        """Navigate up in command history."""
        if self.command_history and self.history_index < len(self.command_history) - 1:
            self.history_index += 1
            self.command_entry.delete(0, tk.END)
            self.command_entry.insert(0, self.command_history[-(self.history_index + 1)])
        return "break"

    def _command_history_down(self, event=None):
        """Navigate down in command history."""
        if self.history_index > 0:
            self.history_index -= 1
            self.command_entry.delete(0, tk.END)
            self.command_entry.insert(0, self.command_history[-(self.history_index + 1)])
        elif self.history_index == 0:
            self.history_index = -1
            self.command_entry.delete(0, tk.END)
        return "break"

    def _show_temporary_status(self, message, duration_ms=2000):
        """Show a temporary status message."""
        original_text = self.status.cget("text")
        self.status.config(text=f"💬 {message}")

        def restore_status():
            self.status.config(text=original_text)

        self.after(duration_ms, restore_status)

    def _mark_resolved(self):
        """Mark the selected ticket as resolved with modern feedback."""
        ticket = self._ensure_ticket_selected()
        if not ticket:
            return

        if ticket.resolved:
            self._show_temporary_status("Ticket is already marked as resolved", 2000)
            return

        ticket.resolved = True
        engine.log_activity(ticket, "Ticket marked as resolved")

        # Refresh displays
        self._refresh_ticket_tree()
        self._render_ticket_details()
        self._render_activity_log()
        self._update_status()

        self._show_temporary_status("✅ Ticket marked as resolved", 3000)

    def _new_tickets(self):
        """Generate new tickets."""
        self.world = seed_world()
        self.world.tickets = generate_tickets(self.world, count=6)
        self.selected_ticket = None

        # Clear all tabs
        self.ticket_text.configure(state="normal")
        self.ticket_text.delete("1.0", tk.END)
        self.ticket_text.configure(state="disabled")

        self.work_notes_text.delete("1.0", tk.END)
        self.resolution_text.delete("1.0", tk.END)

        self.activity_text.configure(state="normal")
        self.activity_text.delete("1.0", tk.END)
        self.activity_text.configure(state="disabled")

        self._refresh_ticket_tree()
        self._update_status()


if __name__ == "__main__":
    app = HelpdeskApp()
    app.mainloop()
