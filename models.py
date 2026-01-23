from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class User:
    username: str
    department: str
    locked: bool = False
    disabled: bool = False
    password_expired: bool = False
    groups: List[str] = field(default_factory=list)
    ou: str = "OU=Users,OU=Company,DC=lab,DC=local"


@dataclass
class Computer:
    name: str
    dns_server: str = "10.0.1.10"
    gpo_applied: bool = True


@dataclass
class Ticket:
    id: int
    title: str
    user: str
    computer: str
    category: str
    root_cause: str
    resolved: bool = False
    notes: str = ""
    work_notes: str = ""
    resolution: str = ""
    activity_log: List[str] = field(default_factory=list)


@dataclass
class WorldState:
    users: Dict[str, User]
    computers: Dict[str, Computer]
    tickets: List[Ticket]
