import random
from typing import Dict, List
from models import WorldState, User, Computer, Ticket


TICKET_TEMPLATES = [
    {
        "title": "Can't access department share",
        "category": "Access",
        "root_causes": ["missing_share_group", "user_disabled"],
        "notes": """Reported By

End User

User

slopez (HR)

Computer

WKS01

Description (User-Reported)

Good morning IT,

I'm trying to access the HR department shared folder to update some employee files, but when I try to open \\fileserver\HR-Share, I get an "Access Denied" error message.

This folder contains important HR documents that I need to access daily for my work. I was able to access it yesterday without any problems. I haven't changed any passwords or made any system changes.

Can you please help me regain access to this folder? It's urgent as I need to prepare for a meeting this afternoon.""",
    },
    {
        "title": "Account locked out",
        "category": "Identity",
        "root_causes": ["account_locked", "user_disabled"],
        "notes": """Reported By

End User

User

jking (Sales)

Computer

WKS01

Description (User-Reported)

Hi IT Team,

I can't log into my computer this morning. When I enter my password, I get a message saying "Your account has been locked due to too many failed login attempts."

I remember my password was working fine yesterday. I might have mistyped it a few times this morning when I was rushing to get to work. I tried waiting and trying again, but I still can't get in.

I have several important sales reports and client presentations that I need to access urgently. Can you please unlock my account so I can get back to work?

Thank you!""",
    },
    {
        "title": "Password expired",
        "category": "Identity",
        "root_causes": ["password_expired"],
        "notes": """Reported By

End User

User

mchen (Finance)

Computer

WKS02

Description (User-Reported)

When I try to log in this morning, I get a message saying my password has expired and needs to be changed.

After entering a new password, it says it was not accepted and sends me back to the login screen. I've tried a few times and now I'm not sure if my account is locked.

I was able to log in yesterday without any issues.""",
    },
    {
        "title": "Can't reach internal site (DNS issue)",
        "category": "Network",
        "root_causes": ["wrong_dns", "gpo_not_applied"],
        "notes": """Reported By

End User

User

mchen (Finance)

Computer

WKS02

Description (User-Reported)

Hello IT,

I'm having trouble accessing the internal finance portal at finance.company.local. When I try to open it in my web browser, I get a "DNS_PROBE_FINISHED_NXDOMAIN" error or sometimes just "This site can't be reached."

Other people in the finance department seem to be able to access it fine - I asked my colleague sitting next to me and they can get to it without any issues.

I need this portal to submit expense reports and check on budget approvals. This is blocking my ability to do my job properly.

Can you please help me resolve this connectivity issue?""",
    },
    {
        "title": "Mapped drive missing (GPO not applied)",
        "category": "GPO",
        "root_causes": ["gpo_not_applied", "wrong_ou"],
        "notes": """Reported By

End User

User

slopez (HR)

Computer

WKS01

Description (User-Reported)

Good morning,

I noticed this morning that my mapped network drive (the F: drive that usually shows up as "HR Documents") is missing from my computer. It normally appears automatically when I log in.

I checked with other HR team members and they all have the F: drive showing up correctly. I tried restarting my computer, but that didn't help.

This drive contains all our HR templates, policies, and important documents that I need to access regularly for my work. Without it, I'm having to navigate through the network manually which is very inconvenient.

Could you please help me get this drive mapping back? It's essential for my daily tasks.""",
    },
]


def seed_world() -> WorldState:
    users: Dict[str, User] = {
        "slopez": User(username="slopez", department="HR", groups=["HR-Users"]),
        "mchen": User(username="mchen", department="Finance", groups=["Finance-Users"]),
        "jking": User(username="jking", department="Sales", groups=["Sales-Users"]),
        "itadmin": User(username="itadmin", department="IT", groups=["IT-Admins"]),
    }

    computers: Dict[str, Computer] = {
        "WKS01": Computer(name="WKS01"),
        "WKS02": Computer(name="WKS02"),
    }

    return WorldState(users=users, computers=computers, tickets=[])


def generate_tickets(world: WorldState, count: int = 5) -> List[Ticket]:
    usernames = list(world.users.keys())
    computer_names = list(world.computers.keys())

    tickets: List[Ticket] = []
    next_id = 1

    for _ in range(count):
        tmpl = random.choice(TICKET_TEMPLATES)
        user = random.choice(usernames)
        comp = random.choice(computer_names)
        cause = random.choice(tmpl["root_causes"])

        t = Ticket(
            id=next_id,
            title=tmpl["title"],
            category=tmpl["category"],
            user=user,
            computer=comp,
            root_cause=cause,
            notes=tmpl["notes"],
        )
        inject_root_cause(world, t)
        tickets.append(t)
        next_id += 1

    return tickets


def inject_root_cause(world: WorldState, ticket: Ticket) -> None:
    u = world.users[ticket.user]
    c = world.computers[ticket.computer]

    if ticket.root_cause == "missing_share_group":
        required = f"{u.department}-Share-Access"
        if required in u.groups:
            u.groups.remove(required)

    elif ticket.root_cause == "user_disabled":
        u.disabled = True

    elif ticket.root_cause == "account_locked":
        u.locked = True

    elif ticket.root_cause == "password_expired":
        u.password_expired = True

    elif ticket.root_cause == "wrong_dns":
        c.dns_server = "1.1.1.1"

    elif ticket.root_cause == "gpo_not_applied":
        c.gpo_applied = False

    elif ticket.root_cause == "wrong_ou":
        u.ou = "OU=Quarantine,OU=Company,DC=lab,DC=local"
