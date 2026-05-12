from typing import List, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from models.team import Team, TeamMember
from models.accounts import Account


def create_team(name: str, description: str, owner_id: int, db: Session) -> Team:
    """Create a new team and add the owner as an admin member."""
    new_team = Team(name=name, description=description, owner_id=owner_id)
    db.add(new_team)
    db.commit()
    db.refresh(new_team)

    owner_member = TeamMember(team_id=new_team.id, user_id=owner_id, role="admin")
    db.add(owner_member)
    db.commit()

    return new_team


def get_user_teams(user_id: int, db: Session) -> List[dict]:
    """Get all teams that the user is a member of."""
    memberships = db.query(TeamMember).filter(TeamMember.user_id == user_id).all()
    
    result = []
    for m in memberships:
        team = db.query(Team).filter(Team.id == m.team_id).first()
        if team:
            result.append({
                "id": team.id,
                "name": team.name,
                "description": team.description,
                "owner_id": team.owner_id,
                "role": m.role,
                "created_at": team.created_at,
            })
    return result


def get_team_members(team_id: int, db: Session) -> List[dict]:
    """Get all members of a team."""
    members = db.query(TeamMember).filter(TeamMember.team_id == team_id).all()
    
    result = []
    for m in members:
        user = db.query(Account).filter(Account.id == m.user_id).first()
        if user:
            result.append({
                "user_id": user.id,
                "username": user.username,
                "email": user.email,
                "role": m.role,
                "joined_at": m.joined_at,
            })
    return result


def add_team_member(team_id: int, user_email: str, role: str, db: Session) -> dict:
    """Add a new member to the team by email."""
    user = db.query(Account).filter(Account.email == user_email).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    existing = db.query(TeamMember).filter(
        TeamMember.team_id == team_id,
        TeamMember.user_id == user.id
    ).first()
    
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User is already a member of this team")

    new_member = TeamMember(team_id=team_id, user_id=user.id, role=role)
    db.add(new_member)
    db.commit()
    
    return {
        "user_id": user.id,
        "username": user.username,
        "email": user.email,
        "role": role
    }


def remove_team_member(team_id: int, user_id: int, db: Session):
    """Remove a member from the team."""
    member = db.query(TeamMember).filter(
        TeamMember.team_id == team_id,
        TeamMember.user_id == user_id
    ).first()
    
    if not member:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found")
        
    team = db.query(Team).filter(Team.id == team_id).first()
    if team and team.owner_id == user_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot remove the owner from the team")

    db.delete(member)
    db.commit()


def check_user_access(team_id: int, user_id: int, db: Session, require_admin: bool = False) -> bool:
    """Check if user has access to the team."""
    member = db.query(TeamMember).filter(
        TeamMember.team_id == team_id,
        TeamMember.user_id == user_id
    ).first()
    
    if not member:
        return False
        
    if require_admin and member.role != "admin":
        return False
        
    return True
