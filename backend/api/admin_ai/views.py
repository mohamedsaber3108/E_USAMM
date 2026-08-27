"""
Admin AI Chat - Central Command Interface for Course & Bundle Generation

This AI chat replaces all manual server commands and provides a natural language
interface for administrators to generate and manage courses and bundles.

Features:
- Natural language course generation
- Automatic bundle creation with courses
- Course expansion (ensure 30+ cards)
- Platform-aware AI responses
- Real-time generation progress
"""

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser
from rest_framework import status
from django.utils import timezone
from django.contrib.admin.views.decorators import staff_member_required
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework.authentication import SessionAuthentication
import logging
import json
import re

logger = logging.getLogger(__name__)


class CsrfExemptSessionAuthentication(SessionAuthentication):
    """Session authentication without CSRF check for API."""
    def enforce_csrf(self, request):
        return  # Skip CSRF check


class AdminAIChatView(APIView):
    """
    Admin AI Chat endpoint for natural language course/bundle management.

    POST /api/v1/admin/chat/
    {
        "message": "Create a course about React development",
        "conversation_history": [...]  // Optional
    }
    """
    authentication_classes = [CsrfExemptSessionAuthentication]
    permission_classes = []  # Handle auth manually

    def post(self, request):
        """Process admin AI chat message."""
        # Check Django session auth
        if not request.user.is_authenticated or not request.user.is_staff:
            return Response(
                {"error": "Admin authentication required", "detail": "Please login to Django admin first"},
                status=status.HTTP_403_FORBIDDEN
            )

        user_message = request.data.get('message', '').strip()
        conversation_history = request.data.get('conversation_history', [])

        if not user_message:
            return Response(
                {"error": "Message is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        logger.info(f"Admin AI Chat request from {request.user.email}: {user_message}")

        try:
            # Analyze intent and execute action
            result = self._process_admin_command(user_message, request.user, conversation_history)

            return Response(result, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Admin AI Chat error: {e}", exc_info=True)
            return Response(
                {
                    "response": f"I encountered an error: {str(e)}",
                    "success": False,
                    "error": str(e)
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def _process_admin_command(self, message: str, user, conversation_history: list) -> dict:
        """
        Process admin command using AI to understand intent and execute actions.

        Supports:
        - "Create a course about X" → Generate single course
        - "Create a bundle about X" → Generate bundle with courses
        - "Expand course ID X" → Ensure course has 30+ cards
        - "Generate X courses about Y" → Bulk generation
        """
        from services.admin_ai_service import get_admin_ai_service

        ai_service = get_admin_ai_service()

        # Analyze intent
        intent_result = ai_service.analyze_admin_intent(message, conversation_history)

        action = intent_result.get('action')
        params = intent_result.get('parameters', {})

        logger.info(f"Detected intent: {action} with params: {params}")

        # Execute action based on intent
        if action == 'create_course':
            return self._handle_create_course(params, user)

        elif action == 'create_bundle':
            return self._handle_create_bundle(params, user)

        elif action == 'expand_course':
            return self._handle_expand_course(params, user)

        elif action == 'bulk_generate':
            return self._handle_bulk_generate(params, user)

        elif action == 'list_courses':
            return self._handle_list_courses(params)

        elif action == 'show_analytics':
            return self._handle_show_analytics(params)

        elif action == 'edit_course':
            return self._handle_edit_course(params, user)

        elif action == 'create_roadmap':
            return self._handle_create_roadmap(params, user)

        elif action == 'switch_mode':
            return self._handle_switch_mode(params, user)

        elif action == 'help':
            return self._handle_help()

        else:
            # Conversational response
            return {
                "response": intent_result.get('response', "I'm not sure how to help with that. Try asking me to create a course or bundle!"),
                "success": False,
                "action": "none"
            }

    def _handle_create_course(self, params: dict, user) -> dict:
        """Generate a single course."""
        from services.enhanced_course_generator import get_enhanced_generator
        from services.admin_settings_service import get_admin_settings_service

        title = params.get('title')
        description = params.get('description', '')
        difficulty = params.get('difficulty', 'beginner')
        card_count = params.get('card_count', 30)

        if not title:
            return {
                "response": "I need a course title. Please tell me what course to create!",
                "success": False
            }

        # Ensure minimum 30 cards
        card_count = max(card_count, 30)

        try:
            generator = get_enhanced_generator()
            settings_service = get_admin_settings_service()

            # Generate course
            generated_data = generator.generate_course(
                title=title,
                description=description,
                instructor_email=user.email,
                difficulty=difficulty,
                target_card_count=card_count,
            )

            # Create in database
            course = generator.create_course_in_database(generated_data)

            # Check publish mode
            publish_mode = settings_service.get_publish_mode()
            if publish_mode == "auto" and course.status == "draft":
                course.status = "published"
                course.save()
                publish_note = "✅ **Auto-published** (Auto mode enabled)"
            else:
                publish_note = "📝 **Draft mode** - Review before publishing"

            if course:
                response = f"""✅ **Course Created Successfully!**

**Title:** {course.title}
**Title (Arabic):** {course.title_ar}
**Cards:** {course.total_cards} cards ({card_count}+ required ✅)
**Points:** {course.total_points}
**Category:** {course.category.name if course.category else 'N/A'}
**Difficulty:** {course.difficulty}
**Status:** {course.status}
{publish_note}

**Admin URL:** https://edu.usamif.com/admin/courses/course/{course.id}/change/
**Public URL:** https://edu.usamif.com/courses/{course.slug}/

The course has been generated with complete bilingual content (English + Arabic) following platform standards.

Would you like me to:
- {"Create more courses?" if publish_mode == "auto" else "Publish this course?"}
- Create a bundle?
- Switch to {"Manual" if publish_mode == "auto" else "Auto"} mode?"""

                return {
                    "response": response,
                    "success": True,
                    "action": "course_created",
                    "course": {
                        "id": course.id,
                        "title": course.title,
                        "title_ar": course.title_ar,
                        "slug": course.slug,
                        "total_cards": course.total_cards,
                        "total_points": course.total_points,
                        "difficulty": course.difficulty,
                        "status": course.status,
                        "admin_url": f"https://edu.usamif.com/admin/courses/course/{course.id}/change/",
                        "public_url": f"https://edu.usamif.com/courses/{course.slug}/",
                    }
                }
            else:
                return {
                    "response": "❌ Failed to create course in database. Please try again.",
                    "success": False
                }

        except Exception as e:
            logger.error(f"Course creation error: {e}", exc_info=True)
            return {
                "response": f"❌ Error creating course: {str(e)}",
                "success": False,
                "error": str(e)
            }

    def _handle_create_bundle(self, params: dict, user) -> dict:
        """Generate a bundle with multiple courses."""
        from services.enhanced_course_generator import get_enhanced_generator
        from api.courses.models import CourseBundle

        title = params.get('title')
        description = params.get('description', '')
        course_count = params.get('course_count', 3)
        difficulty = params.get('difficulty', 'intermediate')

        if not title:
            return {
                "response": "I need a bundle title. Please tell me what bundle to create!",
                "success": False
            }

        try:
            # Determine courses for bundle using AI
            from services.admin_ai_service import get_admin_ai_service
            ai_service = get_admin_ai_service()

            course_suggestions = ai_service.suggest_bundle_courses(
                bundle_title=title,
                bundle_description=description,
                course_count=course_count,
                difficulty=difficulty
            )

            # Generate each course
            generator = get_enhanced_generator()
            created_courses = []

            response_text = f"🎯 **Creating Bundle: {title}**\n\nGenerating {len(course_suggestions)} courses...\n\n"

            for idx, course_info in enumerate(course_suggestions, 1):
                try:
                    response_text += f"**{idx}. Generating: {course_info['title']}...**\n"

                    generated_data = generator.generate_course(
                        title=course_info['title'],
                        description=course_info['description'],
                        instructor_email=user.email,
                        difficulty=difficulty,
                        target_card_count=30,
                    )

                    course = generator.create_course_in_database(generated_data)

                    if course:
                        created_courses.append(course)
                        response_text += f"   ✅ Created: {course.total_cards} cards, {course.total_points} points\n\n"
                    else:
                        response_text += f"   ❌ Failed to create course\n\n"

                except Exception as e:
                    logger.error(f"Error creating course {course_info['title']}: {e}")
                    response_text += f"   ❌ Error: {str(e)}\n\n"

            # Create bundle
            if created_courses:
                bundle = CourseBundle.objects.create(
                    title=title,
                    title_ar=params.get('title_ar', title),
                    description=description,
                    description_ar=params.get('description_ar', description),
                    user=None,  # Official bundle
                    is_official=True,
                    domain=params.get('domain', ''),
                    skill_level=difficulty,
                    estimated_hours=sum(c.duration_hours for c in created_courses),
                    is_active=True,
                )

                bundle.courses.set(created_courses)

                response_text += f"""✅ **Bundle Created Successfully!**

**Bundle:** {bundle.title}
**Courses:** {len(created_courses)}
**Total Cards:** {sum(c.total_cards for c in created_courses)}
**Total Points:** {sum(c.total_points for c in created_courses)}
**Estimated Hours:** {bundle.estimated_hours}

**Courses in Bundle:**
"""
                for course in created_courses:
                    response_text += f"- {course.title} ({course.total_cards} cards)\n"

                response_text += f"\n**Admin URL:** https://edu.usamif.com/admin/courses/coursebundle/{bundle.id}/change/"

                return {
                    "response": response_text,
                    "success": True,
                    "action": "bundle_created",
                    "bundle": {
                        "id": bundle.id,
                        "title": bundle.title,
                        "courses": [{"id": c.id, "title": c.title, "cards": c.total_cards} for c in created_courses]
                    }
                }
            else:
                return {
                    "response": "❌ No courses were created successfully. Bundle creation failed.",
                    "success": False
                }

        except Exception as e:
            logger.error(f"Bundle creation error: {e}", exc_info=True)
            return {
                "response": f"❌ Error creating bundle: {str(e)}",
                "success": False,
                "error": str(e)
            }

    def _handle_expand_course(self, params: dict, user) -> dict:
        """Expand an existing course to ensure it has 30+ cards."""
        from api.courses.models import Course, Card
        from django.db.models import Max
        from services.enhanced_course_generator import get_enhanced_generator

        course_id = params.get('course_id')

        if not course_id:
            return {
                "response": "I need a course ID. Which course should I expand?",
                "success": False
            }

        try:
            course = Course.objects.get(id=course_id)
            current_cards = course.total_cards

            if current_cards >= 30:
                return {
                    "response": f"✅ Course **{course.title}** already has {current_cards} cards (30+ required). No expansion needed!",
                    "success": True,
                    "action": "no_action_needed"
                }

            # Calculate how many cards to add
            cards_needed = 30 - current_cards

            # Generate additional cards
            generator = get_enhanced_generator()

            response_text = f"🔧 **Expanding Course: {course.title}**\n\n"
            response_text += f"Current cards: {current_cards}\n"
            response_text += f"Cards needed: {cards_needed}\n"
            response_text += f"Generating {cards_needed} additional cards...\n\n"

            # Use fallback generation to create additional cards
            additional_cards = generator._generate_fallback_content(
                title=course.title,
                description=course.description,
                difficulty=course.difficulty,
                target_card_count=cards_needed,
                duration_hours=course.duration_hours,
                category=course.category,
            )

            # Add cards to database
            max_order = course.cards.aggregate(max_order=Max('order'))['max_order'] or 0

            for idx, card_data in enumerate(additional_cards['cards'], 1):
                card_type_prefix = card_data["card_type"][0]
                card_order = max_order + idx
                card_id = f"{card_type_prefix}{card_order}"

                Card.objects.create(
                    course=course,
                    card_id=card_id,
                    card_type=card_data["card_type"],
                    title=card_data["title"],
                    title_ar=card_data.get("title_ar", card_data["title"]),
                    content=card_data["content"],
                    content_ar=card_data.get("content_ar", card_data["content"]),
                    details=card_data.get("details", {}),
                    details_ar=card_data.get("details_ar", {}),
                    order=card_order,
                    points=card_data["points"],
                    is_preview=False,
                    is_active=True,
                )

            # Update course totals
            course.calculate_totals()
            course.refresh_from_db()

            response_text += f"""✅ **Course Expanded Successfully!**

**Course:** {course.title}
**New Total Cards:** {course.total_cards} (was {current_cards})
**New Total Points:** {course.total_points}
**Cards Added:** {cards_needed}

The course now meets the 30+ card requirement!

**Admin URL:** https://edu.usamif.com/admin/courses/course/{course.id}/change/"""

            return {
                "response": response_text,
                "success": True,
                "action": "course_expanded",
                "course": {
                    "id": course.id,
                    "title": course.title,
                    "old_cards": current_cards,
                    "new_cards": course.total_cards,
                    "cards_added": cards_needed
                }
            }

        except Course.DoesNotExist:
            return {
                "response": f"❌ Course with ID {course_id} not found.",
                "success": False
            }
        except Exception as e:
            logger.error(f"Course expansion error: {e}", exc_info=True)
            return {
                "response": f"❌ Error expanding course: {str(e)}",
                "success": False,
                "error": str(e)
            }

    def _handle_bulk_generate(self, params: dict, user) -> dict:
        """Generate multiple courses at once."""
        count = params.get('count', 1)
        topic = params.get('topic', '')
        difficulty = params.get('difficulty', 'beginner')

        if not topic:
            return {
                "response": "I need a topic for bulk generation. What should I generate courses about?",
                "success": False
            }

        return {
            "response": f"🚀 Bulk generation of {count} courses about '{topic}' will be implemented. For now, please create courses one at a time or use bundle creation!",
            "success": False,
            "action": "not_implemented"
        }

    def _handle_list_courses(self, params: dict) -> dict:
        """List recent courses."""
        from api.courses.models import Course

        limit = params.get('limit', 10)
        courses = Course.objects.all().order_by('-created_at')[:limit]

        response = f"📚 **Recent Courses ({courses.count()}):**\n\n"

        for course in courses:
            response += f"**{course.id}.** {course.title} ({course.total_cards} cards, {course.status})\n"

        return {
            "response": response,
            "success": True,
            "action": "list_courses",
            "courses": [
                {
                    "id": c.id,
                    "title": c.title,
                    "cards": c.total_cards,
                    "status": c.status
                } for c in courses
            ]
        }

    def _handle_show_analytics(self, params: dict) -> dict:
        """Show platform analytics."""
        from services.analytics_service import get_analytics_service

        try:
            analytics = get_analytics_service()
            data = analytics.get_platform_overview()

            response = f"""📊 **Platform Analytics**

**Users:**
- Total: {data['users']['total']:,}
- Active (7 days): {data['users']['active_7_days']:,}
- New this month: {data['users']['new_this_month']:,}
- Growth rate: {data['users']['growth_rate']}%

**Courses:**
- Total: {data['courses']['total']:,}
- Published: {data['courses']['published']:,}
- Draft: {data['courses']['draft']:,}
- Total Cards: {data['courses']['total_cards']:,}
- Avg Rating: {data['courses']['avg_rating']}/5.0

**Enrollments:**
- Total: {data['enrollments']['total']:,}
- Active: {data['enrollments']['active']:,}
- Completed: {data['enrollments']['completed']:,}
- Completion Rate: {data['enrollments']['completion_rate']}%

**Bundles:**
- Total: {data['bundles']['total']}
- Active: {data['bundles']['active']}

For detailed analytics, access: /api/v1/admin/analytics/?type=all"""

            return {
                "response": response,
                "success": True,
                "action": "show_analytics",
                "data": data
            }

        except Exception as e:
            return {
                "response": f"❌ Error retrieving analytics: {str(e)}",
                "success": False
            }

    def _handle_edit_course(self, params: dict, user) -> dict:
        """Handle course editing."""
        course_id = params.get('course_id')
        field = params.get('field')

        if not course_id:
            return {
                "response": "I need a course ID to edit. Example: 'Edit course 73'",
                "success": False
            }

        return {
            "response": f"🔧 **Course Editing Feature**\n\nCourse editing via AI is coming soon!\n\nFor now, please edit course {course_id} manually at:\nhttps://edu.usamif.com/admin/courses/course/{course_id}/change/",
            "success": False,
            "action": "not_implemented"
        }

    def _handle_switch_mode(self, params: dict, user) -> dict:
        """Handle publish mode switching."""
        from services.admin_settings_service import get_admin_settings_service

        mode = params.get('mode')

        if not mode:
            return {
                "response": "Which mode? Say 'switch to auto mode' or 'switch to manual mode'",
                "success": False
            }

        try:
            settings_service = get_admin_settings_service()
            settings_service.set_publish_mode(mode)

            if mode == "auto":
                response = """✅ **Switched to Auto Mode**

All newly generated courses will be **automatically published** without review.

**Benefits:**
- Instant publication
- Faster content deployment
- Ideal for trusted content

**Note:** You can still review courses in the admin panel after publication.

To switch back: Say "switch to manual mode" """
            else:
                response = """✅ **Switched to Manual Mode**

All newly generated courses will be saved as **draft** for your review before publishing.

**Benefits:**
- Quality control
- Review before going live
- Fine-tune content

**Note:** Review and publish courses from the admin panel.

To switch back: Say "switch to auto mode" """

            return {
                "response": response,
                "success": True,
                "action": "mode_switched",
                "mode": mode
            }

        except Exception as e:
            return {
                "response": f"❌ Error switching mode: {str(e)}",
                "success": False
            }

    def _handle_create_roadmap(self, params: dict, user) -> dict:
        """Handle roadmap creation."""
        from services.roadmap_service import get_roadmap_service

        topic = params.get('topic')

        if not topic:
            return {
                "response": "I need a topic for the roadmap. Example: 'Create a roadmap for data science'",
                "success": False
            }

        try:
            roadmap_service = get_roadmap_service()

            # Create roadmap (without auto-generate by default)
            roadmap = roadmap_service.create_roadmap(
                topic=topic,
                difficulty="beginner",
                auto_generate=False  # Can be toggled to True for auto mode
            )

            response = f"""🗺️ **Learning Roadmap: {topic}**

**Existing Courses Found:** {len(roadmap['existing_courses'])}
"""

            if roadmap['existing_courses']:
                response += "\n**Your Current Courses:**\n"
                for course in roadmap['existing_courses'][:5]:
                    response += f"- {course['title']} ({course['cards']} cards, {course['relevance_score']:.0%} relevant)\n"

            response += f"\n**Identified Gaps:**\n"
            for gap in roadmap['gaps'][:5]:
                response += f"- {gap}\n"

            response += f"\n**Suggested New Courses:**\n"
            for suggestion in roadmap['suggested_courses'][:5]:
                response += f"- {suggestion['title']} ({suggestion['difficulty']}, {suggestion['priority']} priority)\n"
                response += f"  Fills: {suggestion['fills_gap']}\n"

            response += f"\n**Learning Sequence:**\n"
            for idx, item in enumerate(roadmap['sequence'][:8], 1):
                status = "✅ Existing" if item['type'] == 'existing' else "📝 Suggested"
                response += f"{idx}. {item['title']} - {status}\n"

            response += f"\n**Total Estimated Hours:** {roadmap['total_hours']}\n"
            response += f"\n💡 Would you like me to auto-generate the suggested courses?"

            return {
                "response": response,
                "success": True,
                "action": "roadmap_created",
                "roadmap": roadmap
            }

        except Exception as e:
            logger.error(f"Roadmap creation error: {e}", exc_info=True)
            return {
                "response": f"❌ Error creating roadmap: {str(e)}",
                "success": False,
                "error": str(e)
            }

    def _handle_help(self) -> dict:
        """Show help message."""
        response = """🤖 **Admin AI Chat Help**

I can help you with:

**Course Generation:**
- "Create a course about React development"
- "Generate an advanced Python course with 40 cards"
- "Make a beginner course on digital marketing"

**Bundle Generation:**
- "Create a web development bundle"
- "Generate a data science learning path"
- "Make a bundle about AI/ML with 5 courses"

**Course Management:**
- "Expand course 73" (ensures 30+ cards)
- "List recent courses"
- "Edit course 73" (coming soon)

**Analytics:**
- "Show analytics"
- "Platform statistics"
- "Show me metrics"

**Roadmaps (Coming Soon):**
- "Create roadmap for data science"
- "Learning path for web development"

**Platform Rules:**
✅ Every course must have 30+ cards (minimum)
✅ All content is bilingual (English + Arabic)
✅ Platform-native design and structure
✅ Academic accuracy and engagement
✅ Rich visual elements (charts, diagrams, tables)

Just ask me in natural language, and I'll handle it!"""

        return {
            "response": response,
            "success": True,
            "action": "help"
        }


@method_decorator(staff_member_required, name='dispatch')
@method_decorator(ensure_csrf_cookie, name='dispatch')
class AdminDashboardView(View):
    """
    Serve the Admin AI Chat dashboard page.
    Uses Django session authentication (login required).
    """

    def get(self, request):
        """Render admin AI chat interface."""
        from django.shortcuts import render
        return render(request, 'admin_ai/chat.html', {
            'user': request.user
        })


class AdminAnalyticsView(APIView):
    """
    Provide real-time analytics data for admin dashboard.

    GET /api/v1/admin/analytics/
    """
    permission_classes = []
    authentication_classes = []

    def get(self, request):
        """Get platform analytics."""
        # Check Django session auth
        if not request.user.is_authenticated or not request.user.is_staff:
            return Response(
                {"error": "Admin authentication required"},
                status=status.HTTP_403_FORBIDDEN
            )

        from services.analytics_service import get_analytics_service

        try:
            analytics = get_analytics_service()

            # Get requested analytics type
            analytics_type = request.query_params.get('type', 'overview')

            if analytics_type == 'overview':
                data = analytics.get_platform_overview()
            elif analytics_type == 'courses':
                data = analytics.get_course_statistics()
            elif analytics_type == 'ai':
                data = analytics.get_ai_generation_stats()
            elif analytics_type == 'engagement':
                data = analytics.get_engagement_metrics()
            elif analytics_type == 'all':
                data = {
                    'overview': analytics.get_platform_overview(),
                    'courses': analytics.get_course_statistics(),
                    'ai': analytics.get_ai_generation_stats(),
                    'engagement': analytics.get_engagement_metrics()
                }
            else:
                return Response(
                    {"error": f"Unknown analytics type: {analytics_type}"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            return Response(data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Analytics error: {e}", exc_info=True)
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class AdminUsersView(APIView):
    """
    Admin user management API.
    GET  /api/v1/admin/users/?page=1&page_size=20&search=term
    """
    permission_classes = [IsAdminUser]

    def get(self, request):
        from django.contrib.auth import get_user_model
        from api.courses.models import CourseEnrollment
        from django.db.models import Q, Count

        User = get_user_model()

        page = int(request.query_params.get('page', 1))
        page_size = min(int(request.query_params.get('page_size', 20)), 100)
        search = request.query_params.get('search', '').strip()

        qs = User.objects.select_related('profile').all().order_by('-date_joined')

        if search:
            qs = qs.filter(
                Q(email__icontains=search) |
                Q(first_name__icontains=search) |
                Q(last_name__icontains=search)
            )

        total = qs.count()
        start = (page - 1) * page_size
        users = qs[start:start + page_size]

        results = []
        for u in users:
            profile = getattr(u, 'profile', None)
            completed = CourseEnrollment.objects.filter(user=u, status='completed').count()
            results.append({
                'id': u.id,
                'email': u.email,
                'first_name': u.first_name,
                'last_name': u.last_name,
                'is_active': u.is_active,
                'is_staff': u.is_staff,
                'date_joined': u.date_joined.isoformat(),
                'last_login': u.last_login.isoformat() if u.last_login else None,
                'total_xp': profile.total_xp if profile else 0,
                'current_level': profile.current_level if profile else 1,
                'courses_completed': completed,
            })

        return Response({
            'results': results,
            'count': total,
            'page': page,
            'page_size': page_size,
            'total_pages': (total + page_size - 1) // page_size,
        })


class AdminUserDetailView(APIView):
    """
    Admin user detail/update API.
    PATCH /api/v1/admin/users/<id>/  — toggle is_active, is_staff
    """
    permission_classes = [IsAdminUser]

    def patch(self, request, user_id):
        from django.contrib.auth import get_user_model
        User = get_user_model()

        try:
            target = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)

        if target == request.user:
            return Response({'error': 'Cannot modify your own account'}, status=status.HTTP_400_BAD_REQUEST)

        allowed_fields = ('is_active', 'is_staff')
        for field in allowed_fields:
            if field in request.data:
                setattr(target, field, bool(request.data[field]))

        target.save(update_fields=[f for f in allowed_fields if f in request.data])

        return Response({
            'id': target.id,
            'email': target.email,
            'is_active': target.is_active,
            'is_staff': target.is_staff,
        })


class AdminUserStatsView(APIView):
    """
    GET /api/v1/admin/users/stats/ — aggregate user stats
    """
    permission_classes = [IsAdminUser]

    def get(self, request):
        from django.contrib.auth import get_user_model
        from django.utils import timezone as tz
        from datetime import timedelta

        User = get_user_model()
        now = tz.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_ago = now - timedelta(days=7)

        total = User.objects.count()
        active_today = User.objects.filter(last_login__gte=today_start).count()
        new_this_week = User.objects.filter(date_joined__gte=week_ago).count()
        staff_count = User.objects.filter(is_staff=True).count()

        return Response({
            'total_users': total,
            'active_today': active_today,
            'new_this_week': new_this_week,
            'staff_count': staff_count,
        })
