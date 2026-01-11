"""
Middleware for automatic user action logging.
"""

import time
import logging

from django.utils.deprecation import MiddlewareMixin

logger = logging.getLogger(__name__)


class UserActivityLoggingMiddleware(MiddlewareMixin):
    """
    Middleware to log user activity and request/response times.
    Stores timing data in request object for use in views.
    """

    def process_request(self, request):
        """Store request start time."""
        request.start_time = time.time()
        
        # Store user info for logging
        if hasattr(request, "user") and request.user.is_authenticated:
            request.log_user_id = request.user.id
            request.log_username = request.user.username
        else:
            request.log_user_id = None
            request.log_username = "Anonymous"

    def process_response(self, request, response):
        """Calculate and log response time."""
        if hasattr(request, "start_time"):
            duration = time.time() - request.start_time
            request.response_time = duration

            # Log slow requests (>2 seconds)
            if duration > 2.0 and hasattr(request, "log_username"):
                logger.warning(
                    f"Slow request: {request.method} {request.path} "
                    f"User: {request.log_username} "
                    f"Duration: {duration:.2f}s"
                )

        return response

    def process_exception(self, request, exception):
        """Log exceptions with user context."""
        if hasattr(request, "log_username"):
            logger.error(
                f"Exception for user {request.log_username} "
                f"on {request.method} {request.path}: {str(exception)}",
                exc_info=True
            )
        return None


class RequestMetadataMiddleware(MiddlewareMixin):
    """
    Middleware to extract and store request metadata.
    Used for detailed analytics and security.
    """

    def process_request(self, request):
        """Extract and store request metadata."""
        # IP Address (with proxy support)
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            request.client_ip = x_forwarded_for.split(",")[0].strip()
        else:
            request.client_ip = request.META.get("REMOTE_ADDR")

        # User Agent
        request.user_agent = request.META.get("HTTP_USER_AGENT", "")

        # Referrer
        request.referrer = request.META.get("HTTP_REFERER", "")

        return None
