from django.urls import path

from . import (
    views,
    views_assignments,
    views_admin,
    views_automations,
    views_ics,
    views_masar,
    views_materials,
    views_roster,
    views_sessions,
    views_signup,
    views_dashboard,
    views_sponsors,
    views_state,
    views_versions,
)

app_name = "programs"

urlpatterns = [
    path("", views.ProgramListView.as_view(), name="list"),
    # Staff API (two segments, so it never meets the slug route).
    path("admin/programs/", views_admin.AdminProgramListCreateView.as_view(), name="admin-list"),
    path("admin/programs/<int:pk>/", views_admin.AdminProgramDetailView.as_view(), name="admin-detail"),
    path("admin/cohorts/<int:cohort_id>/signups/", views_signup.AdminCohortSignupsView.as_view(), name="admin-cohort-signups"),
    path("admin/cohorts/<int:cohort_id>/promote/", views_signup.AdminCohortPromoteView.as_view(), name="admin-cohort-promote"),
    path("admin/signups/<int:pk>/approve/", views_signup.AdminSignupApproveView.as_view(), name="admin-signup-approve"),
    path("admin/signups/<int:pk>/reject/", views_signup.AdminSignupRejectView.as_view(), name="admin-signup-reject"),
    # P22-A4 Masar settings per cohort (staff, flag PROGRAMS_COHORTS_ENABLED).
    path("admin/masar-settings/", views_masar.MasarSettingsListView.as_view(), name="admin-masar-settings"),
    path("admin/masar-settings/<int:cohort_id>/", views_masar.MasarSettingsDetailView.as_view(), name="admin-masar-setting"),
    # P19-A4 cohort roster (staff, flag PROGRAMS_COHORTS_ENABLED).
    path("admin/cohorts/<int:pk>/roster/", views_roster.CohortRosterView.as_view(), name="admin-roster"),
    path("admin/cohorts/<int:pk>/roster/import/", views_roster.CohortRosterImportView.as_view(), name="admin-roster-import"),
    path("admin/cohorts/<int:pk>/roster/<int:user_id>/", views_roster.CohortRosterMemberView.as_view(), name="admin-roster-member"),
    path("admin/cohorts/<int:pk>/roster/<int:user_id>/move/", views_roster.CohortRosterMoveView.as_view(), name="admin-roster-move"),
    # P19-A8: cohort sessions (staff and instructors), check-in and survey (learners).
    path("admin/cohorts/<int:cohort_id>/sessions/", views_sessions.SessionListCreateView.as_view(), name="cohort-sessions"),
    path("admin/cohorts/<int:cohort_id>/sessions/<int:pk>/", views_sessions.SessionDetailView.as_view(), name="cohort-session"),
    path("admin/cohorts/<int:cohort_id>/sessions/<int:pk>/checklist/", views_sessions.SessionChecklistView.as_view(), name="cohort-session-checklist"),
    path("admin/cohorts/<int:cohort_id>/sessions/<int:pk>/qr/", views_sessions.SessionQRView.as_view(), name="cohort-session-qr"),
    path("admin/cohorts/<int:cohort_id>/sessions/<int:pk>/attendance/", views_sessions.SessionAttendanceView.as_view(), name="cohort-session-attendance"),
    path("admin/cohorts/<int:cohort_id>/sessions/<int:pk>/survey/", views_sessions.SessionSurveyResultsView.as_view(), name="cohort-session-survey"),
    path("admin/cohorts/<int:cohort_id>/materials/", views_materials.MaterialListCreateView.as_view(), name="cohort-materials"),
    path("admin/cohorts/<int:cohort_id>/materials/<int:pk>/", views_materials.MaterialDetailView.as_view(), name="cohort-material"),
    path("admin/cohorts/<int:cohort_id>/teach/", views_materials.TeachView.as_view(), name="cohort-teach"),
    # P19-A7: assignments, grader queue (cohort staff), flag PROGRAMS_ASSIGNMENTS_ENABLED.
    path("admin/cohorts/<int:cohort_id>/assignments/", views_assignments.AssignmentListCreateView.as_view(), name="cohort-assignments"),
    path("admin/cohorts/<int:cohort_id>/assignments/<int:pk>/", views_assignments.AssignmentDetailView.as_view(), name="cohort-assignment"),
    path("admin/cohorts/<int:cohort_id>/grading-queue/", views_assignments.GradingQueueView.as_view(), name="cohort-grading-queue"),
    path("admin/cohorts/<int:cohort_id>/submissions/<int:pk>/claim/", views_assignments.SubmissionClaimView.as_view(), name="cohort-submission-claim"),
    path("admin/cohorts/<int:cohort_id>/submissions/<int:pk>/grade/", views_assignments.SubmissionGradeView.as_view(), name="cohort-submission-grade"),
    path("admin/cohorts/<int:cohort_id>/submissions/<int:pk>/file/", views_assignments.SubmissionFileView.as_view(), name="cohort-submission-file"),
    path("admin/cohorts/<int:cohort_id>/automations/", views_automations.CohortAutomationsView.as_view(), name="cohort-automations"),
    path("sessions/<int:pk>/ics/", views_ics.SessionIcsView.as_view(), name="session-ics"),
    # P19-A6: learner states, at-risk tasks (cohort staff), join-click redirect (learners).
    path("admin/cohorts/<int:cohort_id>/learner-states/", views_state.LearnerStatesView.as_view(), name="cohort-learner-states"),
    path("admin/cohorts/<int:cohort_id>/at-risk-tasks/", views_state.AtRiskTasksView.as_view(), name="cohort-at-risk-tasks"),
    path("admin/cohorts/<int:cohort_id>/at-risk-tasks/<int:pk>/", views_state.AtRiskTaskDetailView.as_view(), name="cohort-at-risk-task"),
    # P19-A6-T4: cohort dashboard, export, instructor's cohort list.
    path("admin/cohorts/<int:cohort_id>/dashboard/", views_dashboard.CohortDashboardView.as_view(), name="cohort-dashboard"),
    path("admin/cohorts/<int:cohort_id>/dashboard/export/", views_dashboard.CohortDashboardExportView.as_view(), name="cohort-dashboard-export"),
    path("admin/instructor/cohorts/", views_dashboard.InstructorCohortsView.as_view(), name="instructor-cohorts"),
    path("sessions/<int:pk>/join/", views_state.SessionJoinView.as_view(), name="session-join"),
    path("sessions/<int:pk>/checkin/", views_sessions.SessionCheckinView.as_view(), name="session-checkin"),
    path("sessions/<int:pk>/survey/", views_sessions.SessionSurveyView.as_view(), name="session-survey"),
    # P19-A3: versions, offers, price band suggestion (staff, flag PROGRAMS_VERSIONS_ENABLED).
    path("admin/programs/<int:pk>/versions/", views_versions.ProgramVersionsView.as_view(), name="admin-versions"),
    path("admin/programs/<int:pk>/price-band/", views_versions.PriceBandView.as_view(), name="admin-price-band"),
    path("admin/versions/<int:pk>/publish/", views_versions.VersionPublishView.as_view(), name="admin-version-publish"),
    path("admin/cohorts/<int:pk>/version/", views_versions.CohortVersionView.as_view(), name="admin-cohort-version"),
    path("admin/version-offers/<int:pk>/approve/", views_versions.OfferApproveView.as_view(), name="admin-offer-approve"),
    path("admin/version-offers/<int:pk>/decline/", views_versions.OfferDeclineView.as_view(), name="admin-offer-decline"),
    # P19-A9-T2 / A4-T6: sponsors and seat pools (staff, flag PROGRAMS_SPONSORS_ENABLED).
    path("admin/sponsors/", views_sponsors.SponsorListView.as_view(), name="admin-sponsors"),
    path("admin/sponsors/<int:pk>/", views_sponsors.SponsorDetailView.as_view(), name="admin-sponsor"),
    path("admin/cohorts/<int:cohort_id>/seat-pools/", views_sponsors.CohortSeatPoolsView.as_view(), name="admin-seat-pools"),
    path("admin/seat-pools/<int:pk>/assign/", views_sponsors.SeatAssignView.as_view(), name="admin-seat-assign"),
    path("admin/seat-pools/<int:pk>/release/", views_sponsors.SeatReleaseView.as_view(), name="admin-seat-release"),
    path("admin/seat-pools/<int:pk>/transfer/", views_sponsors.SeatPoolTransferView.as_view(), name="admin-seat-transfer"),
    # "me/" is declared before the slug route so it is never read as a slug.
    path("me/", views.MyProgramsView.as_view(), name="mine"),
    path("me/certificates/", views.MyCertificatesView.as_view(), name="my-certificates"),
    path("certificates/verify/<str:code>/", views.CertificateVerifyView.as_view(), name="certificate-verify"),
    path("<slug:slug>/", views.ProgramDetailView.as_view(), name="detail"),
    path("<slug:slug>/enroll/", views.ProgramEnrollView.as_view(), name="enroll"),
    path("<slug:slug>/sessions/", views.ProgramSessionsView.as_view(), name="sessions"),
    path("<slug:slug>/cohorts/<int:cohort_id>/materials/", views_materials.LearnerMaterialsView.as_view(), name="cohort-materials-learner"),
    path("<slug:slug>/cohorts/<int:cohort_id>/path/", views_materials.LearnerPathView.as_view(), name="cohort-path-learner"),
    path("<slug:slug>/cohorts/<int:cohort_id>/assignments/", views_assignments.LearnerAssignmentListView.as_view(), name="assignments-learner"),
    path("<slug:slug>/cohorts/<int:cohort_id>/assignments/<int:pk>/", views_assignments.LearnerAssignmentDetailView.as_view(), name="assignment-learner"),
    path("<slug:slug>/cohorts/<int:cohort_id>/assignments/<int:pk>/submit/", views_assignments.LearnerSubmitView.as_view(), name="assignment-submit"),
    path("<slug:slug>/cohorts/<int:cohort_id>/assignments/<int:pk>/submissions/<int:sid>/file/", views_assignments.LearnerSubmissionFileView.as_view(), name="assignment-submission-file"),
    path("<slug:slug>/cohorts/<int:cohort_id>/signup/", views_signup.CohortSignupView.as_view(), name="cohort-signup"),
]
