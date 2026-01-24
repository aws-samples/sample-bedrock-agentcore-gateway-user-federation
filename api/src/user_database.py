"""
Mock User Database
Simulates a database with user-specific information including:
- Personal details (DOB, preferences)
- Conversation history
- Seasonal food preferences
"""

from datetime import datetime, timedelta
import random

# Mock user database - 10 diverse user profiles
USERS_DB = {
    "sarah.chen@example.com": {
        "user_id": "user-001",
        "email": "sarah.chen@example.com",
        "name": "Sarah Chen",
        "first_name": "Sarah",
        "last_name": "Chen",
        "date_of_birth": "1992-03-22",
        "timezone": "America/Los_Angeles",
        "locale": "en_US",
        "account_created": "2023-01-15",
        "account_type": "Premium",
        "preferences": {
            "theme": "dark",
            "notifications_enabled": True,
            "language": "English"
        }
    },
    "marcus.johnson@example.com": {
        "user_id": "user-002",
        "email": "marcus.johnson@example.com",
        "name": "Marcus Johnson",
        "first_name": "Marcus",
        "last_name": "Johnson",
        "date_of_birth": "1988-07-14",
        "timezone": "America/New_York",
        "locale": "en_US",
        "account_created": "2023-03-20",
        "account_type": "Standard",
        "preferences": {
            "theme": "light",
            "notifications_enabled": True,
            "language": "English"
        }
    },
    "priya.sharma@example.com": {
        "user_id": "user-003",
        "email": "priya.sharma@example.com",
        "name": "Priya Sharma",
        "first_name": "Priya",
        "last_name": "Sharma",
        "date_of_birth": "1995-11-08",
        "timezone": "Asia/Kolkata",
        "locale": "en_IN",
        "account_created": "2023-05-10",
        "account_type": "Premium",
        "preferences": {
            "theme": "auto",
            "notifications_enabled": True,
            "language": "English"
        }
    },
    "james.rodriguez@example.com": {
        "user_id": "user-004",
        "email": "james.rodriguez@example.com",
        "name": "James Rodriguez",
        "first_name": "James",
        "last_name": "Rodriguez",
        "date_of_birth": "1990-09-25",
        "timezone": "America/Chicago",
        "locale": "es_US",
        "account_created": "2023-02-14",
        "account_type": "Enterprise",
        "preferences": {
            "theme": "dark",
            "notifications_enabled": False,
            "language": "Spanish"
        }
    },
    "yuki.tanaka@example.com": {
        "user_id": "user-005",
        "email": "yuki.tanaka@example.com",
        "name": "Yuki Tanaka",
        "first_name": "Yuki",
        "last_name": "Tanaka",
        "date_of_birth": "1993-12-30",
        "timezone": "Asia/Tokyo",
        "locale": "ja_JP",
        "account_created": "2023-06-25",
        "account_type": "Premium",
        "preferences": {
            "theme": "light",
            "notifications_enabled": True,
            "language": "Japanese"
        }
    },
    "emma.mueller@example.com": {
        "user_id": "user-006",
        "email": "emma.mueller@example.com",
        "name": "Emma Mueller",
        "first_name": "Emma",
        "last_name": "Mueller",
        "date_of_birth": "1987-04-17",
        "timezone": "Europe/Berlin",
        "locale": "de_DE",
        "account_created": "2023-04-08",
        "account_type": "Standard",
        "preferences": {
            "theme": "light",
            "notifications_enabled": False,
            "language": "German"
        }
    },
    "ahmed.hassan@example.com": {
        "user_id": "user-007",
        "email": "ahmed.hassan@example.com",
        "name": "Ahmed Hassan",
        "first_name": "Ahmed",
        "last_name": "Hassan",
        "date_of_birth": "1991-06-05",
        "timezone": "Europe/London",
        "locale": "en_GB",
        "account_created": "2023-07-12",
        "account_type": "Premium",
        "preferences": {
            "theme": "dark",
            "notifications_enabled": True,
            "language": "English"
        }
    },
    "maria.silva@example.com": {
        "user_id": "user-008",
        "email": "maria.silva@example.com",
        "name": "Maria Silva",
        "first_name": "Maria",
        "last_name": "Silva",
        "date_of_birth": "1994-02-18",
        "timezone": "America/Sao_Paulo",
        "locale": "pt_BR",
        "account_created": "2023-08-05",
        "account_type": "Standard",
        "preferences": {
            "theme": "auto",
            "notifications_enabled": True,
            "language": "Portuguese"
        }
    },
    "david.kim@example.com": {
        "user_id": "user-009",
        "email": "david.kim@example.com",
        "name": "David Kim",
        "first_name": "David",
        "last_name": "Kim",
        "date_of_birth": "1989-10-12",
        "timezone": "America/Denver",
        "locale": "en_US",
        "account_created": "2023-09-20",
        "account_type": "Enterprise",
        "preferences": {
            "theme": "dark",
            "notifications_enabled": True,
            "language": "English"
        }
    },
    "sophie.leblanc@example.com": {
        "user_id": "user-010",
        "email": "sophie.leblanc@example.com",
        "name": "Sophie Leblanc",
        "first_name": "Sophie",
        "last_name": "Leblanc",
        "date_of_birth": "1996-08-07",
        "timezone": "Europe/Paris",
        "locale": "fr_FR",
        "account_created": "2023-10-15",
        "account_type": "Premium",
        "preferences": {
            "theme": "light",
            "notifications_enabled": False,
            "language": "French"
        }
    }
}

# Mock conversation history per user
CONVERSATIONS_DB = {
    "sarah.chen@example.com": [
        {
            "id": "conv-001",
            "timestamp": (datetime.now() - timedelta(days=3)).isoformat(),
            "topic": "Product Research",
            "summary": "Researching cloud infrastructure options",
            "message_count": 15
        },
        {
            "id": "conv-002",
            "timestamp": (datetime.now() - timedelta(days=1)).isoformat(),
            "topic": "Budget Planning",
            "summary": "Discussing quarterly budget allocations",
            "message_count": 8
        },
        {
            "id": "conv-003",
            "timestamp": datetime.now().isoformat(),
            "topic": "Team Coordination",
            "summary": "Coordinating with remote team members",
            "message_count": 12
        }
    ],
    "marcus.johnson@example.com": [
        {
            "id": "conv-011",
            "timestamp": (datetime.now() - timedelta(days=2)).isoformat(),
            "topic": "Travel Planning",
            "summary": "Planning business trip to Seattle",
            "message_count": 6
        },
        {
            "id": "conv-012",
            "timestamp": datetime.now().isoformat(),
            "topic": "Meeting Schedule",
            "summary": "Organizing weekly team meetings",
            "message_count": 4
        }
    ],
    "priya.sharma@example.com": [
        {
            "id": "conv-021",
            "timestamp": (datetime.now() - timedelta(days=4)).isoformat(),
            "topic": "Software Development",
            "summary": "Discussing microservices architecture",
            "message_count": 20
        },
        {
            "id": "conv-022",
            "timestamp": (datetime.now() - timedelta(days=1)).isoformat(),
            "topic": "Code Review",
            "summary": "Reviewing pull requests and feedback",
            "message_count": 10
        }
    ],
    "james.rodriguez@example.com": [
        {
            "id": "conv-031",
            "timestamp": (datetime.now() - timedelta(days=5)).isoformat(),
            "topic": "Client Presentation",
            "summary": "Preparing Q4 results presentation",
            "message_count": 18
        },
        {
            "id": "conv-032",
            "timestamp": datetime.now().isoformat(),
            "topic": "Sales Strategy",
            "summary": "Developing new market entry strategy",
            "message_count": 14
        }
    ],
    "yuki.tanaka@example.com": [
        {
            "id": "conv-041",
            "timestamp": (datetime.now() - timedelta(days=2)).isoformat(),
            "topic": "Design System",
            "summary": "Creating unified design components",
            "message_count": 11
        },
        {
            "id": "conv-042",
            "timestamp": datetime.now().isoformat(),
            "topic": "User Research",
            "summary": "Analyzing user feedback and insights",
            "message_count": 7
        }
    ],
    "emma.mueller@example.com": [
        {
            "id": "conv-051",
            "timestamp": (datetime.now() - timedelta(days=3)).isoformat(),
            "topic": "Data Analysis",
            "summary": "Analyzing customer behavior patterns",
            "message_count": 16
        },
        {
            "id": "conv-052",
            "timestamp": datetime.now().isoformat(),
            "topic": "Report Generation",
            "summary": "Creating automated reporting dashboards",
            "message_count": 9
        }
    ],
    "ahmed.hassan@example.com": [
        {
            "id": "conv-061",
            "timestamp": (datetime.now() - timedelta(days=6)).isoformat(),
            "topic": "Security Audit",
            "summary": "Conducting quarterly security review",
            "message_count": 22
        },
        {
            "id": "conv-062",
            "timestamp": (datetime.now() - timedelta(days=1)).isoformat(),
            "topic": "Compliance Check",
            "summary": "Ensuring GDPR compliance measures",
            "message_count": 13
        }
    ],
    "maria.silva@example.com": [
        {
            "id": "conv-071",
            "timestamp": (datetime.now() - timedelta(days=2)).isoformat(),
            "topic": "Marketing Campaign",
            "summary": "Planning social media strategy",
            "message_count": 8
        },
        {
            "id": "conv-072",
            "timestamp": datetime.now().isoformat(),
            "topic": "Content Creation",
            "summary": "Developing blog post ideas",
            "message_count": 5
        }
    ],
    "david.kim@example.com": [
        {
            "id": "conv-081",
            "timestamp": (datetime.now() - timedelta(days=4)).isoformat(),
            "topic": "Infrastructure Setup",
            "summary": "Setting up Kubernetes clusters",
            "message_count": 19
        },
        {
            "id": "conv-082",
            "timestamp": datetime.now().isoformat(),
            "topic": "Performance Tuning",
            "summary": "Optimizing database query performance",
            "message_count": 11
        }
    ],
    "sophie.leblanc@example.com": [
        {
            "id": "conv-091",
            "timestamp": (datetime.now() - timedelta(days=1)).isoformat(),
            "topic": "Project Management",
            "summary": "Tracking sprint progress and blockers",
            "message_count": 10
        },
        {
            "id": "conv-092",
            "timestamp": datetime.now().isoformat(),
            "topic": "Resource Planning",
            "summary": "Allocating team resources for Q1",
            "message_count": 6
        }
    ]
}

# Seasonal food preferences
SEASONAL_FOODS = {
    "winter": {
        "months": [12, 1, 2],
        "preferences": [
            "Hot Soup",
            "Roasted Vegetables",
            "Warm Stews",
            "Hot Chocolate",
            "Baked Goods"
        ]
    },
    "spring": {
        "months": [3, 4, 5],
        "preferences": [
            "Fresh Salads",
            "Grilled Chicken",
            "Strawberries",
            "Asparagus",
            "Light Pasta"
        ]
    },
    "summer": {
        "months": [6, 7, 8],
        "preferences": [
            "BBQ",
            "Ice Cream",
            "Fresh Fruits",
            "Cold Sandwiches",
            "Smoothies"
        ]
    },
    "fall": {
        "months": [9, 10, 11],
        "preferences": [
            "Pumpkin Dishes",
            "Apple Pie",
            "Warm Soups",
            "Roasted Nuts",
            "Comfort Foods"
        ]
    }
}

# User-specific food preferences per season
USER_FOOD_PREFERENCES = {
    "sarah.chen@example.com": {
        "winter": ["Hot Soup", "Warm Stews", "Hot Chocolate"],
        "spring": ["Fresh Salads", "Grilled Chicken", "Strawberries"],
        "summer": ["BBQ", "Ice Cream", "Fresh Fruits"],
        "fall": ["Pumpkin Dishes", "Apple Pie", "Warm Soups"]
    },
    "marcus.johnson@example.com": {
        "winter": ["Roasted Vegetables", "Baked Goods", "Warm Stews"],
        "spring": ["Asparagus", "Light Pasta", "Fresh Salads"],
        "summer": ["Cold Sandwiches", "Smoothies", "BBQ"],
        "fall": ["Roasted Nuts", "Comfort Foods", "Pumpkin Dishes"]
    },
    "priya.sharma@example.com": {
        "winter": ["Hot Chocolate", "Baked Goods", "Warm Stews"],
        "spring": ["Grilled Chicken", "Strawberries", "Light Pasta"],
        "summer": ["Ice Cream", "Fresh Fruits", "Smoothies"],
        "fall": ["Apple Pie", "Warm Soups", "Comfort Foods"]
    },
    "james.rodriguez@example.com": {
        "winter": ["Warm Stews", "Hot Soup", "Roasted Vegetables"],
        "spring": ["Fresh Salads", "Grilled Chicken", "Asparagus"],
        "summer": ["BBQ", "Fresh Fruits", "Cold Sandwiches"],
        "fall": ["Pumpkin Dishes", "Roasted Nuts", "Warm Soups"]
    },
    "yuki.tanaka@example.com": {
        "winter": ["Hot Soup", "Baked Goods", "Hot Chocolate"],
        "spring": ["Strawberries", "Light Pasta", "Fresh Salads"],
        "summer": ["Ice Cream", "Smoothies", "Fresh Fruits"],
        "fall": ["Apple Pie", "Comfort Foods", "Warm Soups"]
    },
    "emma.mueller@example.com": {
        "winter": ["Roasted Vegetables", "Warm Stews", "Baked Goods"],
        "spring": ["Asparagus", "Grilled Chicken", "Fresh Salads"],
        "summer": ["Cold Sandwiches", "BBQ", "Fresh Fruits"],
        "fall": ["Roasted Nuts", "Pumpkin Dishes", "Comfort Foods"]
    },
    "ahmed.hassan@example.com": {
        "winter": ["Hot Soup", "Warm Stews", "Hot Chocolate"],
        "spring": ["Fresh Salads", "Grilled Chicken", "Strawberries"],
        "summer": ["BBQ", "Ice Cream", "Smoothies"],
        "fall": ["Pumpkin Dishes", "Warm Soups", "Apple Pie"]
    },
    "maria.silva@example.com": {
        "winter": ["Baked Goods", "Hot Chocolate", "Roasted Vegetables"],
        "spring": ["Light Pasta", "Strawberries", "Fresh Salads"],
        "summer": ["Smoothies", "Fresh Fruits", "Ice Cream"],
        "fall": ["Comfort Foods", "Apple Pie", "Roasted Nuts"]
    },
    "david.kim@example.com": {
        "winter": ["Warm Stews", "Hot Soup", "Roasted Vegetables"],
        "spring": ["Grilled Chicken", "Asparagus", "Fresh Salads"],
        "summer": ["BBQ", "Cold Sandwiches", "Fresh Fruits"],
        "fall": ["Pumpkin Dishes", "Warm Soups", "Roasted Nuts"]
    },
    "sophie.leblanc@example.com": {
        "winter": ["Hot Chocolate", "Baked Goods", "Warm Stews"],
        "spring": ["Fresh Salads", "Light Pasta", "Strawberries"],
        "summer": ["Ice Cream", "Smoothies", "Fresh Fruits"],
        "fall": ["Apple Pie", "Comfort Foods", "Warm Soups"]
    }
}


def get_current_season():
    """Determine current season based on month"""
    current_month = datetime.now().month
    for season, data in SEASONAL_FOODS.items():
        if current_month in data["months"]:
            return season
    return "spring"  # Default


def get_user_by_email(email):
    """Get user data by email"""
    return USERS_DB.get(email)


def get_user_conversations(email):
    """Get conversation history for user"""
    return CONVERSATIONS_DB.get(email, [])


def get_user_food_preferences(email, season=None):
    """Get user's food preferences for specified or current season"""
    if season is None:
        season = get_current_season()

    user_prefs = USER_FOOD_PREFERENCES.get(email, {})
    return {
        "season": season,
        "preferences": user_prefs.get(season, SEASONAL_FOODS[season]["preferences"][:3])
    }


def get_complete_user_profile(email):
    """Get complete user profile including all details"""
    user = get_user_by_email(email)
    if not user:
        return None

    season = get_current_season()

    return {
        "personal_info": {
            "name": user["name"],
            "email": user["email"],
            "date_of_birth": user["date_of_birth"],
            "timezone": user["timezone"],
            "locale": user["locale"]
        },
        "account_info": {
            "user_id": user["user_id"],
            "account_created": user["account_created"],
            "account_type": user["account_type"],
            "preferences": user["preferences"]
        },
        "recent_conversations": get_user_conversations(email)[-3:],  # Last 3
        "food_preferences": get_user_food_preferences(email, season),
        "retrieved_at": datetime.now().isoformat()
    }
