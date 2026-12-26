import enum
from decimal import Decimal
from datetime import datetime, timezone
from sqlalchemy import Boolean, Date, DateTime, Enum, Float, ForeignKey, Index, Integer, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from geoalchemy2 import Geometry
from .database import Base

def now(): return datetime.now(timezone.utc)

class UserRole(str, enum.Enum): citizen="citizen"; admin="admin"
class ComplaintStatus(str, enum.Enum): submitted="submitted"; under_review="under_review"; verified="verified"; forwarded="forwarded"; resolved="resolved"; rejected="rejected"
class User(Base):
    __tablename__="users"
    id: Mapped[int]=mapped_column(primary_key=True); email: Mapped[str]=mapped_column(String(320),unique=True,index=True); name: Mapped[str]=mapped_column(String(160)); password_hash: Mapped[str]=mapped_column(String(255)); role: Mapped[UserRole]=mapped_column(Enum(UserRole),default=UserRole.citizen); created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
class Road(Base):
    __tablename__="roads"
    id: Mapped[int]=mapped_column(primary_key=True); source_id: Mapped[str|None]=mapped_column(String(160),index=True); name: Mapped[str|None]=mapped_column(String(255),index=True); classification: Mapped[str|None]=mapped_column(String(80),index=True); surface: Mapped[str|None]=mapped_column(String(80)); length_m: Mapped[float|None]=mapped_column(Float); source: Mapped[str]=mapped_column(String(80),default="OpenStreetMap"); source_url: Mapped[str|None]=mapped_column(Text); license: Mapped[str|None]=mapped_column(String(160)); verified: Mapped[bool]=mapped_column(Boolean,default=False); geometry = mapped_column(Geometry("MULTILINESTRING",srid=4326),nullable=False); updated_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now,onupdate=now)
    __table_args__=(Index("ix_roads_geometry", "geometry", postgresql_using="gist"),)
class RuralRoad(Base):
    __tablename__="rural_roads"
    id: Mapped[int]=mapped_column(primary_key=True); road_id: Mapped[int|None]=mapped_column(ForeignKey("roads.id",ondelete="SET NULL"),index=True); scheme_id: Mapped[str|None]=mapped_column(String(160)); source_id: Mapped[str|None]=mapped_column(String(160)); data: Mapped[str|None]=mapped_column(Text); source_url: Mapped[str|None]=mapped_column(Text)
class Contractor(Base):
    __tablename__="contractors"
    id: Mapped[int]=mapped_column(primary_key=True); name: Mapped[str]=mapped_column(String(255),index=True); registration_id: Mapped[str|None]=mapped_column(String(160)); source_url: Mapped[str|None]=mapped_column(Text)
class Project(Base):
    __tablename__="projects"
    id: Mapped[int]=mapped_column(primary_key=True); name: Mapped[str]=mapped_column(String(400),index=True); tender_number: Mapped[str|None]=mapped_column(String(160),index=True); department: Mapped[str|None]=mapped_column(String(255),index=True); location: Mapped[str|None]=mapped_column(String(255)); status: Mapped[str|None]=mapped_column(String(80),index=True); start_date: Mapped[datetime|None]=mapped_column(Date); completion_date: Mapped[datetime|None]=mapped_column(Date); official_source_url: Mapped[str|None]=mapped_column(Text); is_demo: Mapped[bool]=mapped_column(Boolean,default=False); created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now); finances=relationship("ProjectFinance",back_populates="project",cascade="all, delete-orphan"); documents=relationship("ProjectDocument",back_populates="project",cascade="all, delete-orphan"); contractor_links=relationship("ProjectContractor",back_populates="project",cascade="all, delete-orphan")
class ProjectContractor(Base):
    __tablename__="project_contractors"
    id: Mapped[int]=mapped_column(primary_key=True); project_id: Mapped[int]=mapped_column(ForeignKey("projects.id",ondelete="CASCADE"),index=True); contractor_id: Mapped[int]=mapped_column(ForeignKey("contractors.id",ondelete="RESTRICT"),index=True); source_document_id: Mapped[int|None]=mapped_column(ForeignKey("project_documents.id",ondelete="SET NULL")); project=relationship("Project",back_populates="contractor_links"); contractor=relationship("Contractor")
    __table_args__=(UniqueConstraint("project_id","contractor_id"),)
class ProjectFinance(Base):
    __tablename__="project_finances"
    id: Mapped[int]=mapped_column(primary_key=True); project_id: Mapped[int]=mapped_column(ForeignKey("projects.id",ondelete="CASCADE"),index=True); measure: Mapped[str]=mapped_column(String(32)); amount: Mapped[Decimal]=mapped_column(Numeric(16,2)); currency: Mapped[str]=mapped_column(String(3),default="INR"); verified: Mapped[bool]=mapped_column(Boolean,default=False); source_document_id: Mapped[int|None]=mapped_column(ForeignKey("project_documents.id",ondelete="SET NULL")); source_url: Mapped[str|None]=mapped_column(Text); created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now); project=relationship("Project",back_populates="finances")
class ProjectDocument(Base):
    __tablename__="project_documents"
    id: Mapped[int]=mapped_column(primary_key=True); project_id: Mapped[int]=mapped_column(ForeignKey("projects.id",ondelete="CASCADE"),index=True); title: Mapped[str]=mapped_column(String(255)); url: Mapped[str]=mapped_column(Text); storage_path: Mapped[str|None]=mapped_column(Text); document_type: Mapped[str|None]=mapped_column(String(80)); verified: Mapped[bool]=mapped_column(Boolean,default=False); uploaded_by: Mapped[int|None]=mapped_column(ForeignKey("users.id",ondelete="SET NULL")); created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now); project=relationship("Project",back_populates="documents")
class RoadProjectRelationship(Base):
    __tablename__="road_project_relationships"
    id: Mapped[int]=mapped_column(primary_key=True); road_id: Mapped[int]=mapped_column(ForeignKey("roads.id",ondelete="CASCADE"),index=True); project_id: Mapped[int]=mapped_column(ForeignKey("projects.id",ondelete="CASCADE"),index=True); relationship_type: Mapped[str|None]=mapped_column(String(80)); source_document_id: Mapped[int|None]=mapped_column(ForeignKey("project_documents.id",ondelete="SET NULL"))
    __table_args__=(UniqueConstraint("road_id","project_id"),)
class Complaint(Base):
    __tablename__="complaints"
    id: Mapped[int]=mapped_column(primary_key=True); reference: Mapped[str]=mapped_column(String(24),unique=True,index=True); user_id: Mapped[int|None]=mapped_column(ForeignKey("users.id",ondelete="SET NULL"),index=True); road_id: Mapped[int|None]=mapped_column(ForeignKey("roads.id",ondelete="SET NULL"),index=True); category: Mapped[str]=mapped_column(String(80)); description: Mapped[str]=mapped_column(Text); status: Mapped[ComplaintStatus]=mapped_column(Enum(ComplaintStatus),default=ComplaintStatus.submitted,index=True); latitude: Mapped[float|None]=mapped_column(Float); longitude: Mapped[float|None]=mapped_column(Float); created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now); updated_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now,onupdate=now)
class ComplaintImage(Base):
    __tablename__="complaint_images"
    id: Mapped[int]=mapped_column(primary_key=True); complaint_id: Mapped[int]=mapped_column(ForeignKey("complaints.id",ondelete="CASCADE"),index=True); storage_path: Mapped[str]=mapped_column(Text); content_type: Mapped[str|None]=mapped_column(String(100)); created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
class RoadUpdate(Base):
    __tablename__="road_updates"
    id: Mapped[int]=mapped_column(primary_key=True); road_id: Mapped[int]=mapped_column(ForeignKey("roads.id",ondelete="CASCADE"),index=True); title: Mapped[str]=mapped_column(String(255)); description: Mapped[str|None]=mapped_column(Text); source_url: Mapped[str|None]=mapped_column(Text); created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
class Verification(Base):
    __tablename__="verifications"
    id: Mapped[int]=mapped_column(primary_key=True); entity_type: Mapped[str]=mapped_column(String(80)); entity_id: Mapped[int]=mapped_column(Integer); status: Mapped[str]=mapped_column(String(32)); source_document_id: Mapped[int|None]=mapped_column(ForeignKey("project_documents.id",ondelete="SET NULL")); reviewer_id: Mapped[int|None]=mapped_column(ForeignKey("users.id",ondelete="SET NULL")); note: Mapped[str|None]=mapped_column(Text); created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
class AuditLog(Base):
    __tablename__="audit_logs"
    id: Mapped[int]=mapped_column(primary_key=True); user_id: Mapped[int|None]=mapped_column(ForeignKey("users.id",ondelete="SET NULL")); action: Mapped[str]=mapped_column(String(100)); entity_type: Mapped[str]=mapped_column(String(80)); entity_id: Mapped[int]=mapped_column(Integer); detail: Mapped[str|None]=mapped_column(Text); created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now,index=True)
