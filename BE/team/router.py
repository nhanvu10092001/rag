from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from database import get_db
from middleware.rbac import get_current_user
from models.accounts import Account
from models.team import Team, TeamMember
from team.schemas import TeamCreate, TeamResponse, TeamMemberCreate, TeamMemberResponse
from logs import logger

router = APIRouter(prefix="/teams", tags=["TEAMS"])


@router.post("/", response_model=TeamResponse, status_code=status.HTTP_201_CREATED)
def create_team(
    team_in: TeamCreate,
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_user)
):
    """Create a new team/workspace."""
    team = Team(
        name=team_in.name,
        description=team_in.description,
        owner_id=current_user.id
    )
    db.add(team)
    db.commit()
    db.refresh(team)

    # Add owner as admin member
    member = TeamMember(team_id=team.id, user_id=current_user.id, role="admin")
    db.add(member)
    db.commit()

    return team


@router.get("/", response_model=List[TeamResponse])
def get_my_teams(
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_user)
):
    """List teams that the current user belongs to."""
    teams = (
        db.query(Team)
        .join(TeamMember, Team.id == TeamMember.team_id)
        .filter(TeamMember.user_id == current_user.id)
        .all()
    )
    return teams


@router.get("/{team_id}", response_model=TeamResponse)
def get_team(
    team_id: int,
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_user)
):
    """Get a specific team."""
    member = db.query(TeamMember).filter(
        TeamMember.team_id == team_id,
        TeamMember.user_id == current_user.id
    ).first()
    
    if not member and current_user.role not in ["admin", "superadmin"]:
        raise HTTPException(status_code=403, detail="Not a member of this team")

    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
        
    return team


@router.post("/{team_id}/members", response_model=TeamMemberResponse)
def add_team_member(
    team_id: int,
    member_in: TeamMemberCreate,
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_user)
):
    """Add a user to the team. Only team admins can do this."""
    # Check caller is admin of this team
    caller = db.query(TeamMember).filter(
        TeamMember.team_id == team_id,
        TeamMember.user_id == current_user.id,
        TeamMember.role == "admin"
    ).first()
    
    if not caller and current_user.role not in ["admin", "superadmin"]:
        raise HTTPException(status_code=403, detail="Not an admin of this team")

    # Check target user exists
    target_user = db.query(Account).filter(Account.id == member_in.user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="User to invite not found")

    # Check if already in team
    existing = db.query(TeamMember).filter(
        TeamMember.team_id == team_id,
        TeamMember.user_id == member_in.user_id
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="User is already a member")

    new_member = TeamMember(
        team_id=team_id,
        user_id=member_in.user_id,
        role=member_in.role
    )
    db.add(new_member)
    db.commit()
    db.refresh(new_member)

    return {
        "id": new_member.id,
        "team_id": new_member.team_id,
        "user_id": new_member.user_id,
        "role": new_member.role,
        "joined_at": new_member.joined_at,
        "username": target_user.username,
        "email": target_user.email
    }


@router.get("/{team_id}/members", response_model=List[TeamMemberResponse])
def get_team_members(
    team_id: int,
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_user)
):
    """Get members of a team."""
    member = db.query(TeamMember).filter(
        TeamMember.team_id == team_id,
        TeamMember.user_id == current_user.id
    ).first()
    
    if not member and current_user.role not in ["admin", "superadmin"]:
        raise HTTPException(status_code=403, detail="Not a member of this team")

    members = db.query(TeamMember, Account).join(Account, TeamMember.user_id == Account.id).filter(
        TeamMember.team_id == team_id
    ).all()
    
    return [
        {
            "id": m.TeamMember.id,
            "team_id": m.TeamMember.team_id,
            "user_id": m.TeamMember.user_id,
            "role": m.TeamMember.role,
            "joined_at": m.TeamMember.joined_at,
            "username": m.Account.username,
            "email": m.Account.email
        }
        for m in members
    ]
