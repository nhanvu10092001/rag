"""ENT-4: Multi-workspace (Team) Isolation."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import List, Optional
from pydantic import BaseModel
import datetime

from database import get_db
from models.accounts import Account
from models.team import Team, TeamMember
from auth.service import get_current_user

router = APIRouter(prefix="/teams", tags=["Workspaces"])

# --- Schemas ---
class TeamCreate(BaseModel):
    name: str
    description: Optional[str] = None

class TeamResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    owner_id: int
    created_at: datetime.datetime
    
class InviteMemberRequest(BaseModel):
    email: str
    role: str = "member"

class TeamMemberResponse(BaseModel):
    user_id: int
    email: str
    role: str
    joined_at: datetime.datetime

# --- Endpoints ---

@router.post("", response_model=TeamResponse)
def create_team(team_in: TeamCreate, db: Session = Depends(get_db), current_user: Account = Depends(get_current_user)):
    """Create a new workspace (team)."""
    new_team = Team(
        name=team_in.name,
        description=team_in.description,
        owner_id=current_user.id
    )
    db.add(new_team)
    db.commit()
    db.refresh(new_team)
    
    # Add owner as admin member
    member = TeamMember(
        team_id=new_team.id,
        user_id=current_user.id,
        role="admin"
    )
    db.add(member)
    db.commit()
    
    return new_team


@router.get("", response_model=List[TeamResponse])
def get_user_teams(db: Session = Depends(get_db), current_user: Account = Depends(get_current_user)):
    """List all workspaces the user belongs to."""
    query = text("""
        SELECT t.id, t.name, t.description, t.owner_id, t.created_at
        FROM teams t
        JOIN team_members tm ON t.id = tm.team_id
        WHERE tm.user_id = :user_id
    """)
    rows = db.execute(query, {"user_id": current_user.id}).fetchall()
    return [dict(row._mapping) for row in rows]


@router.post("/{team_id}/members", response_model=TeamMemberResponse)
def invite_member(team_id: int, request: InviteMemberRequest, db: Session = Depends(get_db), current_user: Account = Depends(get_current_user)):
    """Invite a user to the workspace by email."""
    # Check if current user is admin of the team
    membership = db.query(TeamMember).filter_by(team_id=team_id, user_id=current_user.id).first()
    if not membership or membership.role != "admin":
        raise HTTPException(status_code=403, detail="Only workspace admins can invite members.")
        
    target_user = db.query(Account).filter_by(email=request.email).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found.")
        
    existing = db.query(TeamMember).filter_by(team_id=team_id, user_id=target_user.id).first()
    if existing:
        raise HTTPException(status_code=400, detail="User is already in the workspace.")
        
    new_member = TeamMember(
        team_id=team_id,
        user_id=target_user.id,
        role=request.role
    )
    db.add(new_member)
    db.commit()
    db.refresh(new_member)
    
    return {
        "user_id": target_user.id,
        "email": target_user.email,
        "role": new_member.role,
        "joined_at": new_member.joined_at
    }

@router.get("/{team_id}/members", response_model=List[TeamMemberResponse])
def get_team_members(team_id: int, db: Session = Depends(get_db), current_user: Account = Depends(get_current_user)):
    """List all members of a workspace."""
    membership = db.query(TeamMember).filter_by(team_id=team_id, user_id=current_user.id).first()
    if not membership:
        raise HTTPException(status_code=403, detail="Not a member of this workspace.")
        
    query = text("""
        SELECT a.id as user_id, a.email, tm.role, tm.joined_at
        FROM team_members tm
        JOIN accounts a ON tm.user_id = a.id
        WHERE tm.team_id = :team_id
    """)
    rows = db.execute(query, {"team_id": team_id}).fetchall()
    return [dict(row._mapping) for row in rows]
