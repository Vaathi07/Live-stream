#!/usr/bin/env python3
"""
Backend API Testing for Physics Wallah-style Learning App
Tests all core backend functionality including authentication, courses, live sessions, chat, and enrollment.
"""

import requests
import json
import time
from datetime import datetime, timezone
from typing import Dict, Any

# Configuration
BASE_URL = "https://educast-2.preview.emergentagent.com/api"
TIMEOUT = 30

class BackendTester:
    def __init__(self):
        self.base_url = BASE_URL
        self.session = requests.Session()
        self.session.timeout = TIMEOUT
        self.test_results = {}
        self.auth_tokens = {}
        self.test_data = {}
        
    def log_result(self, test_name: str, success: bool, message: str, details: Any = None):
        """Log test results"""
        self.test_results[test_name] = {
            "success": success,
            "message": message,
            "details": details,
            "timestamp": datetime.now().isoformat()
        }
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}: {message}")
        if details and not success:
            print(f"   Details: {details}")
    
    def make_request(self, method: str, endpoint: str, data: Dict = None, headers: Dict = None, auth_token: str = None):
        """Make HTTP request with error handling"""
        url = f"{self.base_url}{endpoint}"
        
        # Set up headers
        request_headers = {"Content-Type": "application/json"}
        if headers:
            request_headers.update(headers)
        if auth_token:
            request_headers["Authorization"] = f"Bearer {auth_token}"
            
        try:
            if method.upper() == "GET":
                response = self.session.get(url, headers=request_headers)
            elif method.upper() == "POST":
                response = self.session.post(url, json=data, headers=request_headers)
            elif method.upper() == "PUT":
                response = self.session.put(url, json=data, headers=request_headers)
            elif method.upper() == "DELETE":
                response = self.session.delete(url, headers=request_headers)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
                
            return response
        except requests.exceptions.RequestException as e:
            return None, str(e)
    
    def test_sample_data_initialization(self):
        """Test sample data initialization endpoint"""
        print("\n=== Testing Sample Data Initialization ===")
        
        response = self.make_request("POST", "/init-sample-data")
        
        if response is None:
            self.log_result("Sample Data Init", False, "Failed to connect to server")
            return False
            
        if response.status_code == 200:
            try:
                data = response.json()
                if "message" in data and "successfully" in data["message"].lower():
                    self.log_result("Sample Data Init", True, "Sample data initialized successfully")
                    return True
                else:
                    self.log_result("Sample Data Init", False, "Unexpected response format", data)
                    return False
            except json.JSONDecodeError:
                self.log_result("Sample Data Init", False, "Invalid JSON response", response.text)
                return False
        else:
            self.log_result("Sample Data Init", False, f"HTTP {response.status_code}", response.text)
            return False
    
    def test_user_registration(self):
        """Test user registration"""
        print("\n=== Testing User Registration ===")
        
        # Test student registration
        student_data = {
            "email": "student@physicswallahtesting.com",
            "password": "StudentPass123",
            "name": "Arjun Kumar",
            "role": "student",
            "class_level": "JEE"
        }
        
        response = self.make_request("POST", "/auth/register", student_data)
        
        if response is None:
            self.log_result("Student Registration", False, "Failed to connect to server")
            return False
            
        if response.status_code == 200:
            try:
                data = response.json()
                if "token" in data and "user" in data:
                    self.auth_tokens["student"] = data["token"]
                    self.test_data["student"] = data["user"]
                    self.log_result("Student Registration", True, f"Student registered: {data['user']['name']}")
                else:
                    self.log_result("Student Registration", False, "Missing token or user in response", data)
                    return False
            except json.JSONDecodeError:
                self.log_result("Student Registration", False, "Invalid JSON response", response.text)
                return False
        elif response.status_code == 400 and "already registered" in response.text:
            # User already exists, try to login instead
            self.log_result("Student Registration", True, "User already exists (expected in testing)")
        else:
            self.log_result("Student Registration", False, f"HTTP {response.status_code}", response.text)
            return False
        
        # Test teacher registration
        teacher_data = {
            "email": "teacher@physicswallahtesting.com",
            "password": "TeacherPass123",
            "name": "Dr. Priya Sharma",
            "role": "teacher",
            "class_level": "JEE"
        }
        
        response = self.make_request("POST", "/auth/register", teacher_data)
        
        if response.status_code == 200:
            try:
                data = response.json()
                if "token" in data and "user" in data:
                    self.auth_tokens["teacher"] = data["token"]
                    self.test_data["teacher"] = data["user"]
                    self.log_result("Teacher Registration", True, f"Teacher registered: {data['user']['name']}")
                    return True
                else:
                    self.log_result("Teacher Registration", False, "Missing token or user in response", data)
                    return False
            except json.JSONDecodeError:
                self.log_result("Teacher Registration", False, "Invalid JSON response", response.text)
                return False
        elif response.status_code == 400 and "already registered" in response.text:
            # User already exists, try to login instead
            self.log_result("Teacher Registration", True, "User already exists (expected in testing)")
            return True
        else:
            self.log_result("Teacher Registration", False, f"HTTP {response.status_code}", response.text)
            return False
    
    def test_user_login(self):
        """Test user login"""
        print("\n=== Testing User Login ===")
        
        # Test student login
        login_data = {
            "email": "student@physicswallahtesting.com",
            "password": "StudentPass123"
        }
        
        response = self.make_request("POST", "/auth/login", login_data)
        
        if response is None:
            self.log_result("Student Login", False, "Failed to connect to server")
            return False
            
        if response.status_code == 200:
            try:
                data = response.json()
                if "token" in data and "user" in data:
                    self.auth_tokens["student"] = data["token"]
                    self.test_data["student"] = data["user"]
                    self.log_result("Student Login", True, f"Student login successful: {data['user']['name']}")
                else:
                    self.log_result("Student Login", False, "Missing token or user in response", data)
                    return False
            except json.JSONDecodeError:
                self.log_result("Student Login", False, "Invalid JSON response", response.text)
                return False
        else:
            self.log_result("Student Login", False, f"HTTP {response.status_code}", response.text)
            return False
        
        # Test teacher login
        login_data = {
            "email": "teacher@physicswallahtesting.com",
            "password": "TeacherPass123"
        }
        
        response = self.make_request("POST", "/auth/login", login_data)
        
        if response.status_code == 200:
            try:
                data = response.json()
                if "token" in data and "user" in data:
                    self.auth_tokens["teacher"] = data["token"]
                    self.test_data["teacher"] = data["user"]
                    self.log_result("Teacher Login", True, f"Teacher login successful: {data['user']['name']}")
                    return True
                else:
                    self.log_result("Teacher Login", False, "Missing token or user in response", data)
                    return False
            except json.JSONDecodeError:
                self.log_result("Teacher Login", False, "Invalid JSON response", response.text)
                return False
        else:
            self.log_result("Teacher Login", False, f"HTTP {response.status_code}", response.text)
            return False
    
    def test_course_management(self):
        """Test course management APIs"""
        print("\n=== Testing Course Management ===")
        
        # Test getting all courses
        response = self.make_request("GET", "/courses")
        
        if response is None:
            self.log_result("Get All Courses", False, "Failed to connect to server")
            return False
            
        if response.status_code == 200:
            try:
                courses = response.json()
                if isinstance(courses, list) and len(courses) > 0:
                    self.test_data["sample_courses"] = courses
                    self.log_result("Get All Courses", True, f"Retrieved {len(courses)} courses")
                else:
                    self.log_result("Get All Courses", False, "No courses found or invalid format", courses)
                    return False
            except json.JSONDecodeError:
                self.log_result("Get All Courses", False, "Invalid JSON response", response.text)
                return False
        else:
            self.log_result("Get All Courses", False, f"HTTP {response.status_code}", response.text)
            return False
        
        # Test course filtering by category
        response = self.make_request("GET", "/courses?category=Physics")
        
        if response.status_code == 200:
            try:
                physics_courses = response.json()
                physics_count = len([c for c in physics_courses if c.get("category") == "Physics"])
                if physics_count > 0:
                    self.log_result("Filter Courses by Category", True, f"Found {physics_count} Physics courses")
                else:
                    self.log_result("Filter Courses by Category", False, "No Physics courses found")
                    return False
            except json.JSONDecodeError:
                self.log_result("Filter Courses by Category", False, "Invalid JSON response", response.text)
                return False
        else:
            self.log_result("Filter Courses by Category", False, f"HTTP {response.status_code}", response.text)
            return False
        
        # Test course filtering by class level
        response = self.make_request("GET", "/courses?class_level=JEE")
        
        if response.status_code == 200:
            try:
                jee_courses = response.json()
                jee_count = len([c for c in jee_courses if c.get("class_level") == "JEE"])
                if jee_count > 0:
                    self.log_result("Filter Courses by Class Level", True, f"Found {jee_count} JEE courses")
                else:
                    self.log_result("Filter Courses by Class Level", False, "No JEE courses found")
                    return False
            except json.JSONDecodeError:
                self.log_result("Filter Courses by Class Level", False, "Invalid JSON response", response.text)
                return False
        else:
            self.log_result("Filter Courses by Class Level", False, f"HTTP {response.status_code}", response.text)
            return False
        
        # Test creating a new course (teacher only)
        if "teacher" in self.auth_tokens:
            course_data = {
                "title": "Advanced Calculus for JEE Main",
                "description": "Complete calculus course covering limits, derivatives, and integrals",
                "category": "Mathematics",
                "class_level": "JEE",
                "price": 2499.0,
                "is_free": False,
                "thumbnail": "https://images.unsplash.com/photo-1509228468518-180dd4864904?w=400&h=300&fit=crop",
                "video_count": 75,
                "duration": "100+ hours"
            }
            
            response = self.make_request("POST", "/courses", course_data, auth_token=self.auth_tokens["teacher"])
            
            if response.status_code == 200:
                try:
                    new_course = response.json()
                    if "id" in new_course and new_course.get("title") == course_data["title"]:
                        self.test_data["created_course"] = new_course
                        self.log_result("Create Course (Teacher)", True, f"Course created: {new_course['title']}")
                    else:
                        self.log_result("Create Course (Teacher)", False, "Invalid course creation response", new_course)
                        return False
                except json.JSONDecodeError:
                    self.log_result("Create Course (Teacher)", False, "Invalid JSON response", response.text)
                    return False
            else:
                self.log_result("Create Course (Teacher)", False, f"HTTP {response.status_code}", response.text)
                return False
        
        return True
    
    def test_live_session_management(self):
        """Test live session management APIs"""
        print("\n=== Testing Live Session Management ===")
        
        # Test getting all live sessions
        response = self.make_request("GET", "/live-sessions")
        
        if response is None:
            self.log_result("Get Live Sessions", False, "Failed to connect to server")
            return False
            
        if response.status_code == 200:
            try:
                sessions = response.json()
                if isinstance(sessions, list):
                    self.test_data["live_sessions"] = sessions
                    self.log_result("Get Live Sessions", True, f"Retrieved {len(sessions)} live sessions")
                else:
                    self.log_result("Get Live Sessions", False, "Invalid sessions format", sessions)
                    return False
            except json.JSONDecodeError:
                self.log_result("Get Live Sessions", False, "Invalid JSON response", response.text)
                return False
        else:
            self.log_result("Get Live Sessions", False, f"HTTP {response.status_code}", response.text)
            return False
        
        # Test creating a new live session (teacher only)
        if "teacher" in self.auth_tokens and "sample_courses" in self.test_data:
            session_data = {
                "title": "Mathematics - Trigonometry Live Session",
                "description": "Complete trigonometry concepts with problem solving",
                "course_id": self.test_data["sample_courses"][0]["id"],
                "youtube_link": "https://www.youtube.com/embed/dQw4w9WgXcQ",
                "scheduled_time": datetime.now(timezone.utc).isoformat(),
                "category": "Mathematics",
                "class_level": "JEE"
            }
            
            response = self.make_request("POST", "/live-sessions", session_data, auth_token=self.auth_tokens["teacher"])
            
            if response.status_code == 200:
                try:
                    new_session = response.json()
                    if "id" in new_session and new_session.get("title") == session_data["title"]:
                        self.test_data["created_session"] = new_session
                        self.log_result("Create Live Session (Teacher)", True, f"Session created: {new_session['title']}")
                    else:
                        self.log_result("Create Live Session (Teacher)", False, "Invalid session creation response", new_session)
                        return False
                except json.JSONDecodeError:
                    self.log_result("Create Live Session (Teacher)", False, "Invalid JSON response", response.text)
                    return False
            else:
                self.log_result("Create Live Session (Teacher)", False, f"HTTP {response.status_code}", response.text)
                return False
        
        # Test updating session status (teacher only)
        if "teacher" in self.auth_tokens and "created_session" in self.test_data:
            session_id = self.test_data["created_session"]["id"]
            response = self.make_request("PUT", f"/live-sessions/{session_id}/status?is_live=true", auth_token=self.auth_tokens["teacher"])
            
            if response.status_code == 200:
                try:
                    result = response.json()
                    if "message" in result:
                        self.log_result("Update Session Status (Teacher)", True, "Session status updated successfully")
                    else:
                        self.log_result("Update Session Status (Teacher)", False, "Invalid status update response", result)
                        return False
                except json.JSONDecodeError:
                    self.log_result("Update Session Status (Teacher)", False, "Invalid JSON response", response.text)
                    return False
            else:
                self.log_result("Update Session Status (Teacher)", False, f"HTTP {response.status_code}", response.text)
                return False
        
        return True
    
    def test_enrollment_system(self):
        """Test enrollment system APIs"""
        print("\n=== Testing Enrollment System ===")
        
        # Test course enrollment (student)
        if "student" in self.auth_tokens and "sample_courses" in self.test_data:
            course_id = self.test_data["sample_courses"][0]["id"]
            response = self.make_request("POST", f"/enroll/{course_id}", auth_token=self.auth_tokens["student"])
            
            if response is None:
                self.log_result("Course Enrollment", False, "Failed to connect to server")
                return False
                
            if response.status_code == 200:
                try:
                    result = response.json()
                    if "message" in result and "enrolled" in result["message"].lower():
                        self.log_result("Course Enrollment", True, "Successfully enrolled in course")
                    else:
                        self.log_result("Course Enrollment", False, "Invalid enrollment response", result)
                        return False
                except json.JSONDecodeError:
                    self.log_result("Course Enrollment", False, "Invalid JSON response", response.text)
                    return False
            else:
                self.log_result("Course Enrollment", False, f"HTTP {response.status_code}", response.text)
                return False
        
        # Test getting enrolled courses
        if "student" in self.auth_tokens:
            response = self.make_request("GET", "/my-courses", auth_token=self.auth_tokens["student"])
            
            if response.status_code == 200:
                try:
                    my_courses = response.json()
                    if isinstance(my_courses, list):
                        self.log_result("Get My Courses", True, f"Retrieved {len(my_courses)} enrolled courses")
                        return True
                    else:
                        self.log_result("Get My Courses", False, "Invalid my courses format", my_courses)
                        return False
                except json.JSONDecodeError:
                    self.log_result("Get My Courses", False, "Invalid JSON response", response.text)
                    return False
            else:
                self.log_result("Get My Courses", False, f"HTTP {response.status_code}", response.text)
                return False
        
        return True
    
    def test_chat_system(self):
        """Test chat system APIs"""
        print("\n=== Testing Chat System ===")
        
        # Test sending a chat message (student)
        if "student" in self.auth_tokens and "live_sessions" in self.test_data and len(self.test_data["live_sessions"]) > 0:
            session_id = self.test_data["live_sessions"][0]["id"]
            message_data = {
                "session_id": session_id,
                "message": "Great explanation sir! Can you solve one more example?"
            }
            
            response = self.make_request("POST", "/chat", message_data, auth_token=self.auth_tokens["student"])
            
            if response is None:
                self.log_result("Send Chat Message", False, "Failed to connect to server")
                return False
                
            if response.status_code == 200:
                try:
                    chat_message = response.json()
                    if "id" in chat_message and chat_message.get("message") == message_data["message"]:
                        self.test_data["chat_message"] = chat_message
                        self.log_result("Send Chat Message", True, f"Message sent: {chat_message['message'][:50]}...")
                    else:
                        self.log_result("Send Chat Message", False, "Invalid chat message response", chat_message)
                        return False
                except json.JSONDecodeError:
                    self.log_result("Send Chat Message", False, "Invalid JSON response", response.text)
                    return False
            else:
                self.log_result("Send Chat Message", False, f"HTTP {response.status_code}", response.text)
                return False
        
        # Test getting chat messages
        if "live_sessions" in self.test_data and len(self.test_data["live_sessions"]) > 0:
            session_id = self.test_data["live_sessions"][0]["id"]
            response = self.make_request("GET", f"/chat/{session_id}")
            
            if response.status_code == 200:
                try:
                    messages = response.json()
                    if isinstance(messages, list):
                        self.log_result("Get Chat Messages", True, f"Retrieved {len(messages)} chat messages")
                        return True
                    else:
                        self.log_result("Get Chat Messages", False, "Invalid chat messages format", messages)
                        return False
                except json.JSONDecodeError:
                    self.log_result("Get Chat Messages", False, "Invalid JSON response", response.text)
                    return False
            else:
                self.log_result("Get Chat Messages", False, f"HTTP {response.status_code}", response.text)
                return False
        
        return True
    
    def run_all_tests(self):
        """Run all backend tests"""
        print("🚀 Starting Backend API Testing for Physics Wallah-style Learning App")
        print(f"Testing against: {self.base_url}")
        print("=" * 80)
        
        # Run tests in order
        tests = [
            ("Sample Data Initialization", self.test_sample_data_initialization),
            ("User Registration", self.test_user_registration),
            ("User Login", self.test_user_login),
            ("Course Management", self.test_course_management),
            ("Live Session Management", self.test_live_session_management),
            ("Enrollment System", self.test_enrollment_system),
            ("Chat System", self.test_chat_system)
        ]
        
        passed = 0
        failed = 0
        
        for test_name, test_func in tests:
            try:
                if test_func():
                    passed += 1
                else:
                    failed += 1
            except Exception as e:
                self.log_result(test_name, False, f"Test execution error: {str(e)}")
                failed += 1
        
        # Print summary
        print("\n" + "=" * 80)
        print("🏁 BACKEND TESTING SUMMARY")
        print("=" * 80)
        print(f"✅ Tests Passed: {passed}")
        print(f"❌ Tests Failed: {failed}")
        print(f"📊 Success Rate: {(passed/(passed+failed)*100):.1f}%")
        
        if failed == 0:
            print("\n🎉 ALL BACKEND TESTS PASSED! The Physics Wallah-style Learning App backend is working correctly.")
        else:
            print(f"\n⚠️  {failed} test(s) failed. Please check the details above.")
        
        return failed == 0

if __name__ == "__main__":
    tester = BackendTester()
    success = tester.run_all_tests()
    exit(0 if success else 1)