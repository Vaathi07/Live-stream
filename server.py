from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from motor.motor_asyncio import AsyncIOMotorClient
from typing import List, Optional
from datetime import datetime, timezone
import os
import uuid
import jwt
import bcrypt
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="EduCast Live Stream API", version="2.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database setup
MONGO_URL = os.environ.get("MONGO_URL")
DB_NAME = os.environ.get("DB_NAME", "educast_db")

client = AsyncIOMotorClient(MONGO_URL)
db = client[DB_NAME]

# Security
security = HTTPBearer()
JWT_SECRET = "your-secret-key-change-in-production"

# Enhanced Pydantic Models
class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    name: str
    role: str  # "student" or "teacher"
    class_level: Optional[str] = None
    profile_pic: Optional[str] = None
    bio: Optional[str] = None
    phone: Optional[str] = None
    enrolled_courses: List[str] = Field(default_factory=list)
    completed_courses: List[str] = Field(default_factory=list)
    total_watch_time: int = Field(default=0)  # in minutes
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class UserCreate(BaseModel):
    email: str
    password: str
    name: str
    role: str = "student"
    class_level: Optional[str] = None
    phone: Optional[str] = None

class UserLogin(BaseModel):
    email: str
    password: str

class Course(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    description: str
    teacher_name: str
    teacher_id: str
    subject: str
    youtube_video_id: str
    thumbnail: Optional[str] = None
    duration: Optional[str] = None
    duration_minutes: int = Field(default=0)
    class_level: Optional[str] = None
    is_live: bool = False
    is_featured: bool = False
    scheduled_time: Optional[str] = None
    price: float = Field(default=0.0)
    discount_price: Optional[float] = None
    rating: float = Field(default=4.5)
    total_ratings: int = Field(default=0)
    enrolled_count: int = Field(default=0)
    views: int = Field(default=0)
    difficulty_level: str = Field(default="Beginner")  # Beginner, Intermediate, Advanced
    tags: List[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class CourseCreate(BaseModel):
    title: str
    description: str
    subject: str
    youtube_video_id: str
    thumbnail: Optional[str] = None
    duration: Optional[str] = None
    duration_minutes: int = Field(default=0)
    class_level: Optional[str] = None
    is_live: bool = False
    is_featured: bool = False
    scheduled_time: Optional[str] = None
    price: float = Field(default=0.0)
    discount_price: Optional[float] = None
    difficulty_level: str = Field(default="Beginner")
    tags: List[str] = Field(default_factory=list)

class CourseRating(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    course_id: str
    user_id: str
    user_name: str
    rating: int  # 1-5
    review: Optional[str] = None
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class CourseRatingCreate(BaseModel):
    course_id: str
    rating: int
    review: Optional[str] = None

class Enrollment(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    course_id: str
    user_id: str
    enrolled_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    progress: float = Field(default=0.0)  # 0-100%
    watch_time: int = Field(default=0)  # in minutes
    completed: bool = Field(default=False)

class ChatMessage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    course_id: str
    user_name: str
    user_id: str
    message: str
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    is_teacher: bool = Field(default=False)

class ChatMessageCreate(BaseModel):
    course_id: str
    message: str

class Notification(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    title: str
    message: str
    type: str  # "course", "live", "reminder"
    is_read: bool = Field(default=False)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

# Helper functions
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_token(user_data: dict) -> str:
    return jwt.encode(user_data, JWT_SECRET, algorithm="HS256")

def verify_token(token: str) -> dict:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    user_data = verify_token(token)
    user = await db.users.find_one({"id": user_data["id"]})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return User(**user)

# Sample data initialization
async def init_sample_data():
    # Check if sample data exists
    existing_courses = await db.courses.count_documents({})
    if existing_courses == 0:
        sample_courses = [
            {
                "id": str(uuid.uuid4()),
                "title": "Physics - Laws of Motion & Dynamics",
                "description": "Master Newton's laws with practical examples, problem-solving techniques, and exam strategies for JEE/NEET",
                "teacher_name": "Dr. Alakh Pandey",
                "teacher_id": "teacher1",
                "subject": "Physics",
                "youtube_video_id": "kKKM8Y-u7ds",
                "thumbnail": "https://img.youtube.com/vi/kKKM8Y-u7ds/maxresdefault.jpg",
                "duration": "45 mins",
                "duration_minutes": 45,
                "class_level": "Class 11-12",
                "is_live": False,
                "is_featured": True,
                "price": 299.0,
                "discount_price": 199.0,
                "rating": 4.8,
                "total_ratings": 1250,
                "enrolled_count": 15420,
                "views": 45680,
                "difficulty_level": "Intermediate",
                "tags": ["JEE", "NEET", "Physics", "Mechanics"],
                "created_at": datetime.now(timezone.utc).isoformat()
            },
            {
                "id": str(uuid.uuid4()),
                "title": "Chemistry - Organic Chemistry Complete",
                "description": "Complete organic chemistry from basics to advanced with reaction mechanisms and shortcuts",
                "teacher_name": "Ms. Shivani Bhargava",
                "teacher_id": "teacher2",
                "subject": "Chemistry",
                "youtube_video_id": "QImCld9YubE",
                "thumbnail": "https://img.youtube.com/vi/QImCld9YubE/maxresdefault.jpg",
                "duration": "1 hr 15 mins",
                "duration_minutes": 75,
                "class_level": "Class 12",
                "is_live": False,
                "is_featured": True,
                "price": 399.0,
                "discount_price": 299.0,
                "rating": 4.9,
                "total_ratings": 980,
                "enrolled_count": 12350,
                "views": 38920,
                "difficulty_level": "Advanced",
                "tags": ["JEE", "NEET", "Chemistry", "Organic"],
                "created_at": datetime.now(timezone.utc).isoformat()
            },
            {
                "id": str(uuid.uuid4()),
                "title": "🔴 LIVE: Mathematics - Calculus Master Class",
                "description": "Live interactive session on integration techniques, applications and JEE Advanced problems",
                "teacher_name": "Prof. Vineet Khatri",
                "teacher_id": "teacher3",
                "subject": "Mathematics",
                "youtube_video_id": "rfG8ce4nNh0",
                "thumbnail": "https://img.youtube.com/vi/rfG8ce4nNh0/maxresdefault.jpg",
                "duration": "2 hours",
                "duration_minutes": 120,
                "class_level": "Class 12",
                "is_live": True,
                "is_featured": True,
                "scheduled_time": datetime.now(timezone.utc).isoformat(),
                "price": 0.0,
                "rating": 4.7,
                "total_ratings": 856,
                "enrolled_count": 8970,
                "views": 25630,
                "difficulty_level": "Advanced",
                "tags": ["JEE", "Mathematics", "Calculus", "Live"],
                "created_at": datetime.now(timezone.utc).isoformat()
            },
            {
                "id": str(uuid.uuid4()),
                "title": "Biology - Human Physiology & Anatomy",
                "description": "Detailed study of human body systems with diagrams, mnemonics and NEET exam focus",
                "teacher_name": "Dr. Pradeep Kshetrapal",
                "teacher_id": "teacher4",
                "subject": "Biology",
                "youtube_video_id": "VitFvNvRIIY",
                "thumbnail": "https://img.youtube.com/vi/VitFvNvRIIY/maxresdefault.jpg",
                "duration": "55 mins",
                "duration_minutes": 55,
                "class_level": "Class 11",
                "is_live": False,
                "is_featured": False,
                "price": 249.0,
                "discount_price": 149.0,
                "rating": 4.6,
                "total_ratings": 742,
                "enrolled_count": 9840,
                "views": 28750,
                "difficulty_level": "Intermediate",
                "tags": ["NEET", "Biology", "Human Body", "Physiology"],
                "created_at": datetime.now(timezone.utc).isoformat()
            },
            {
                "id": str(uuid.uuid4()),
                "title": "Computer Science - Data Structures & Algorithms",
                "description": "Master DSA with coding examples, time complexity analysis and interview preparation",
                "teacher_name": "Mr. Love Babbar",
                "teacher_id": "teacher5",
                "subject": "Computer Science",
                "youtube_video_id": "92S4zgXN17o",
                "thumbnail": "https://img.youtube.com/vi/92S4zgXN17o/maxresdefault.jpg",
                "duration": "1 hr 30 mins",
                "duration_minutes": 90,
                "class_level": "College",
                "is_live": False,
                "is_featured": True,
                "price": 599.0,
                "discount_price": 399.0,
                "rating": 4.9,
                "total_ratings": 2156,
                "enrolled_count": 18760,
                "views": 67890,
                "difficulty_level": "Advanced",
                "tags": ["Programming", "DSA", "Interview", "Coding"],
                "created_at": datetime.now(timezone.utc).isoformat()
            },
            {
                "id": str(uuid.uuid4()),
                "title": "English - Grammar & Communication Skills",
                "description": "Improve your English grammar, speaking confidence and competitive exam preparation",
                "teacher_name": "Ms. Anchal Ma'am",
                "teacher_id": "teacher6",
                "subject": "English",
                "youtube_video_id": "dQw4w9WgXcQ",
                "thumbnail": "https://img.youtube.com/vi/dQw4w9WgXcQ/maxresdefault.jpg",
                "duration": "40 mins",
                "duration_minutes": 40,
                "class_level": "All Classes",
                "is_live": False,
                "is_featured": False,
                "price": 199.0,
                "discount_price": 99.0,
                "rating": 4.4,
                "total_ratings": 563,
                "enrolled_count": 7230,
                "views": 19840,
                "difficulty_level": "Beginner",
                "tags": ["English", "Grammar", "Communication", "Language"],
                "created_at": datetime.now(timezone.utc).isoformat()
            }
        ]
        await db.courses.insert_many(sample_courses)

# API Routes
@app.on_event("startup")
async def startup_event():
    await init_sample_data()

@app.post("/api/auth/register")
async def register(user_data: UserCreate):
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="User already exists")
    
    hashed_password = hash_password(user_data.password)
    user = User(
        email=user_data.email,
        name=user_data.name,
        role=user_data.role,
        class_level=user_data.class_level,
        phone=user_data.phone
    )
    
    user_dict = user.dict()
    user_dict["password"] = hashed_password
    
    await db.users.insert_one(user_dict)
    
    token = create_token({"id": user.id, "email": user.email, "role": user.role})
    return {"token": token, "user": user}

@app.post("/api/auth/login")
async def login(user_data: UserLogin):
    user = await db.users.find_one({"email": user_data.email})
    if not user or not verify_password(user_data.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = create_token({"id": user["id"], "email": user["email"], "role": user["role"]})
    user_response = User(**user)
    return {"token": token, "user": user_response}

@app.get("/api/courses", response_model=List[Course])
async def get_courses(subject: Optional[str] = None, search: Optional[str] = None, 
                     featured: Optional[bool] = None, limit: Optional[int] = None):
    query = {}
    if subject:
        query["subject"] = subject
    if featured is not None:
        query["is_featured"] = featured
    if search:
        query["$or"] = [
            {"title": {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}},
            {"teacher_name": {"$regex": search, "$options": "i"}}
        ]
    
    cursor = db.courses.find(query).sort("rating", -1)
    if limit:
        cursor = cursor.limit(limit)
    
    courses = await cursor.to_list(length=None)
    return [Course(**course) for course in courses]

@app.get("/api/courses/live", response_model=List[Course])
async def get_live_courses():
    courses = await db.courses.find({"is_live": True}).sort("scheduled_time", 1).to_list(length=None)
    return [Course(**course) for course in courses]

@app.get("/api/courses/featured", response_model=List[Course])
async def get_featured_courses():
    courses = await db.courses.find({"is_featured": True}).sort("rating", -1).limit(6).to_list(length=None)
    return [Course(**course) for course in courses]

@app.get("/api/courses/subjects")
async def get_subjects():
    subjects = await db.courses.distinct("subject")
    return {"subjects": subjects}

@app.get("/api/courses/{course_id}", response_model=Course)
async def get_course(course_id: str):
    course = await db.courses.find_one({"id": course_id})
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    
    # Increment views
    await db.courses.update_one({"id": course_id}, {"$inc": {"views": 1}})
    course["views"] += 1
    
    return Course(**course)

@app.post("/api/courses", response_model=Course)
async def create_course(course_data: CourseCreate, current_user: User = Depends(get_current_user)):
    if current_user.role != "teacher":
        raise HTTPException(status_code=403, detail="Only teachers can create courses")
    
    course = Course(
        **course_data.dict(),
        teacher_name=current_user.name,
        teacher_id=current_user.id
    )
    
    await db.courses.insert_one(course.dict())
    return course

@app.post("/api/courses/{course_id}/enroll")
async def enroll_course(course_id: str, current_user: User = Depends(get_current_user)):
    # Check if course exists
    course = await db.courses.find_one({"id": course_id})
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    
    # Check if already enrolled
    existing_enrollment = await db.enrollments.find_one({
        "course_id": course_id, 
        "user_id": current_user.id
    })
    if existing_enrollment:
        raise HTTPException(status_code=400, detail="Already enrolled in this course")
    
    # Create enrollment
    enrollment = Enrollment(course_id=course_id, user_id=current_user.id)
    await db.enrollments.insert_one(enrollment.dict())
    
    # Update course enrollment count
    await db.courses.update_one({"id": course_id}, {"$inc": {"enrolled_count": 1}})
    
    # Update user enrolled courses
    await db.users.update_one(
        {"id": current_user.id}, 
        {"$push": {"enrolled_courses": course_id}}
    )
    
    return {"message": "Successfully enrolled in course"}

@app.get("/api/user/enrollments", response_model=List[Course])
async def get_user_enrollments(current_user: User = Depends(get_current_user)):
    enrollments = await db.enrollments.find({"user_id": current_user.id}).to_list(length=None)
    course_ids = [enrollment["course_id"] for enrollment in enrollments]
    
    if not course_ids:
        return []
    
    courses = await db.courses.find({"id": {"$in": course_ids}}).to_list(length=None)
    return [Course(**course) for course in courses]

@app.post("/api/courses/{course_id}/rate")
async def rate_course(course_id: str, rating_data: CourseRatingCreate, 
                     current_user: User = Depends(get_current_user)):
    # Check if course exists
    course = await db.courses.find_one({"id": course_id})
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    
    # Check if user already rated
    existing_rating = await db.course_ratings.find_one({
        "course_id": course_id,
        "user_id": current_user.id
    })
    
    if existing_rating:
        # Update existing rating
        await db.course_ratings.update_one(
            {"course_id": course_id, "user_id": current_user.id},
            {"$set": {"rating": rating_data.rating, "review": rating_data.review}}
        )
    else:
        # Create new rating
        rating = CourseRating(
            course_id=course_id,
            user_id=current_user.id,
            user_name=current_user.name,
            rating=rating_data.rating,
            review=rating_data.review
        )
        await db.course_ratings.insert_one(rating.dict())
        await db.courses.update_one({"id": course_id}, {"$inc": {"total_ratings": 1}})
    
    # Recalculate average rating
    ratings = await db.course_ratings.find({"course_id": course_id}).to_list(length=None)
    avg_rating = sum(r["rating"] for r in ratings) / len(ratings)
    await db.courses.update_one({"id": course_id}, {"$set": {"rating": round(avg_rating, 1)}})
    
    return {"message": "Rating submitted successfully"}

@app.get("/api/courses/{course_id}/ratings")
async def get_course_ratings(course_id: str):
    ratings = await db.course_ratings.find({"course_id": course_id}).sort("created_at", -1).to_list(length=50)
    return [CourseRating(**rating) for rating in ratings]

@app.get("/api/chat/{course_id}", response_model=List[ChatMessage])
async def get_chat_messages(course_id: str):
    messages = await db.chat_messages.find({"course_id": course_id}).sort("timestamp", 1).to_list(length=100)
    return [ChatMessage(**message) for message in messages]

@app.post("/api/chat", response_model=ChatMessage)
async def send_message(message_data: ChatMessageCreate, current_user: User = Depends(get_current_user)):
    message = ChatMessage(
        course_id=message_data.course_id,
        user_name=current_user.name,
        user_id=current_user.id,
        message=message_data.message,
        is_teacher=current_user.role == "teacher"
    )
    
    await db.chat_messages.insert_one(message.dict())
    return message

@app.get("/api/user/profile")
async def get_profile(current_user: User = Depends(get_current_user)):
    # Get enrollment stats
    enrollments = await db.enrollments.find({"user_id": current_user.id}).to_list(length=None)
    total_enrolled = len(enrollments)
    completed = len([e for e in enrollments if e.get("completed", False)])
    
    profile_data = current_user.dict()
    profile_data.update({
        "total_enrolled": total_enrolled,
        "completed_courses": completed,
        "in_progress": total_enrolled - completed
    })
    
    return profile_data

@app.get("/api/stats/dashboard")
async def get_dashboard_stats():
    total_courses = await db.courses.count_documents({})
    live_courses = await db.courses.count_documents({"is_live": True})
    total_students = await db.users.count_documents({"role": "student"})
    featured_courses = await db.courses.count_documents({"is_featured": True})
    
    return {
        "total_courses": total_courses,
        "live_courses": live_courses,
        "total_students": total_students,
        "featured_courses": featured_courses
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)