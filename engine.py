import re
from typing import Tuple, Optional
from models import WorldState, Ticket, User, Computer


def log_activity(ticket: Ticket, message: str) -> None:
    """Add an entry to the ticket's activity log."""
    from datetime import datetime
    timestamp = datetime.now().strftime("%H:%M:%S")
    ticket.activity_log.append(f"[{timestamp}] {message}")


def parse_command(command: str) -> Tuple[str, list]:
    """Parse a command string into command name and arguments."""
    parts = command.strip().split()
    if not parts:
        return "", []

    cmd = parts[0].lower()
    args = parts[1:]
    return cmd, args


def execute_command(world: WorldState, ticket: Ticket, command: str) -> str:
    """Execute a command and return the result message."""
    cmd, args = parse_command(command)

    if cmd == "investigate":
        return cmd_investigate(world, ticket)
    elif cmd == "unlock":
        if len(args) != 1:
            return "❌ Usage: unlock <username>"
        return cmd_unlock_account(world, ticket, args[0])
    elif cmd == "enable":
        if len(args) != 1:
            return "❌ Usage: enable <username>"
        return cmd_enable_account(world, ticket, args[0])
    elif cmd == "resetpw":
        if len(args) != 1:
            return "❌ Usage: resetpw <username>"
        return cmd_reset_password(world, ticket, args[0])
    elif cmd == "addgroup":
        if len(args) != 2:
            return "❌ Usage: addgroup <username> <groupname>"
        return cmd_add_group(world, ticket, args[0], args[1])
    elif cmd == "setdns":
        if len(args) != 2:
            return "❌ Usage: setdns <computer> <ip>"
        return cmd_set_dns(world, ticket, args[0], args[1])
    elif cmd == "gpupdate":
        if len(args) != 1:
            return "❌ Usage: gpupdate <computer>"
        return cmd_gpupdate(world, ticket, args[0])
    elif cmd == "moveou":
        if len(args) != 2:
            return "❌ Usage: moveou <username> <ou_path>"
        return cmd_move_ou(world, ticket, args[0], " ".join(args[1:]))
    elif cmd == "getuser":
        if len(args) != 1:
            return "❌ Usage: getuser <username>"
        return cmd_get_user_info(world, ticket, args[0])
    elif cmd == "getcomputer":
        if len(args) != 1:
            return "❌ Usage: getcomputer <computername>"
        return cmd_get_computer_info(world, ticket, args[0])
    elif cmd == "help":
        return cmd_help()
    else:
        return f"❌ Unknown command: {cmd}. Type 'help' for available commands."


def cmd_investigate(world: WorldState, ticket: Ticket) -> str:
    """Investigate the current ticket's user and computer."""
    u = world.users[ticket.user]
    c = world.computers[ticket.computer]

    log_activity(ticket, "Investigation performed")

    result = "🔍 Investigation Results:\n"
    result += f"User {u.username}:\n"
    result += f"  - Department: {u.department}\n"
    result += f"  - Status: {'Disabled' if u.disabled else 'Enabled'}\n"
    result += f"  - Locked: {u.locked}\n"
    result += f"  - Password Expired: {u.password_expired}\n"
    result += f"  - OU: {u.ou}\n"
    result += f"  - Groups: {', '.join(u.groups) if u.groups else '(none)'}\n\n"
    result += f"Computer {c.name}:\n"
    result += f"  - DNS Server: {c.dns_server}\n"
    result += f"  - GPO Applied: {c.gpo_applied}"

    return result


def cmd_unlock_account(world: WorldState, ticket: Ticket, username: str) -> str:
    """Unlock a user account."""
    if username not in world.users:
        return f"❌ User {username} not found."

    u = world.users[username]
    if not u.locked:
        return f"ℹ️ Account {username} is not locked."

    u.locked = False
    log_activity(ticket, f"Unlocked account for user {username}")
    return f"✅ Account {username} unlocked."


def cmd_enable_account(world: WorldState, ticket: Ticket, username: str) -> str:
    """Enable a user account."""
    if username not in world.users:
        return f"❌ User {username} not found."

    u = world.users[username]
    if not u.disabled:
        return f"ℹ️ Account {username} is not disabled."

    u.disabled = False
    log_activity(ticket, f"Enabled account for user {username}")
    return f"✅ Account {username} enabled."


def cmd_reset_password(world: WorldState, ticket: Ticket, username: str) -> str:
    """Reset a user's password (clear expired flag)."""
    if username not in world.users:
        return f"❌ User {username} not found."

    u = world.users[username]
    if not u.password_expired:
        return f"ℹ️ Password for {username} is not expired."

    u.password_expired = False
    log_activity(ticket, f"Reset password for user {username}")
    return f"✅ Password reset for {username}."


def cmd_add_group(world: WorldState, ticket: Ticket, username: str, groupname: str) -> str:
    """Add a user to a group."""
    if username not in world.users:
        return f"❌ User {username} not found."

    u = world.users[username]
    if groupname in u.groups:
        return f"ℹ️ User {username} is already in group {groupname}."

    u.groups.append(groupname)
    log_activity(ticket, f"Added user {username} to group {groupname}")
    return f"✅ Added {username} to group {groupname}."


def cmd_set_dns(world: WorldState, ticket: Ticket, computer: str, ip: str) -> str:
    """Set DNS server for a computer."""
    if computer not in world.computers:
        return f"❌ Computer {computer} not found."

    c = world.computers[computer]
    old_dns = c.dns_server
    c.dns_server = ip
    log_activity(ticket, f"Changed DNS for {computer} from {old_dns} to {ip}")
    return f"✅ DNS server for {computer} set to {ip}."


def cmd_gpupdate(world: WorldState, ticket: Ticket, computer: str) -> str:
    """Apply Group Policy to a computer."""
    if computer not in world.computers:
        return f"❌ Computer {computer} not found."

    c = world.computers[computer]
    if c.gpo_applied:
        return f"ℹ️ GPO is already applied to {computer}."

    c.gpo_applied = True
    log_activity(ticket, f"Applied GPO to computer {computer}")
    return f"✅ GPO applied to {computer}."


def cmd_move_ou(world: WorldState, ticket: Ticket, username: str, ou_path: str) -> str:
    """Move a user to a different OU."""
    if username not in world.users:
        return f"❌ User {username} not found."

    u = world.users[username]
    old_ou = u.ou
    u.ou = ou_path
    log_activity(ticket, f"Moved user {username} from {old_ou} to {ou_path}")
    return f"✅ User {username} moved to OU: {ou_path}."


def cmd_get_user_info(world: WorldState, ticket: Ticket, username: str) -> str:
    """Get detailed information about a user."""
    if username not in world.users:
        return f"❌ User {username} not found."

    u = world.users[username]
    log_activity(ticket, f"Retrieved user information for {username}")

    result = f"👤 User Information: {username}\n"
    result += f"Department: {u.department}\n"
    result += f"Status: {'Disabled' if u.disabled else 'Enabled'}\n"
    result += f"Locked: {u.locked}\n"
    result += f"Password Expired: {u.password_expired}\n"
    result += f"OU: {u.ou}\n"
    result += f"Groups: {', '.join(u.groups) if u.groups else '(none)'}"

    return result


def cmd_get_computer_info(world: WorldState, ticket: Ticket, computer: str) -> str:
    """Get detailed information about a computer."""
    if computer not in world.computers:
        return f"❌ Computer {computer} not found."

    c = world.computers[computer]
    log_activity(ticket, f"Retrieved computer information for {computer}")

    result = f"🖥️ Computer Information: {computer}\n"
    result += f"DNS Server: {c.dns_server}\n"
    result += f"GPO Applied: {c.gpo_applied}"

    return result


def cmd_help() -> str:
    """Show available commands."""
    return """🔧 Available Commands:

investigate                    - Investigate current ticket's user/computer
unlock <username>             - Unlock a user account
enable <username>             - Enable a user account
resetpw <username>            - Reset user password (clear expired flag)
addgroup <username> <group>   - Add user to a group
setdns <computer> <ip>        - Set DNS server for computer
gpupdate <computer>           - Apply Group Policy to computer
moveou <username> <ou_path>   - Move user to different OU
getuser <username>            - Get detailed user information
getcomputer <computer>        - Get detailed computer information
help                          - Show this help message"""
