"""Import all database models so Alembic can discover their metadata."""

from theervu.modules.cases.models import (
    CaseEvent,
    CaseIntakeDetail,
    CaseParty,
    CaseRecord,
    CaseStatusHistory,
)
from theervu.modules.chatbot.models import (
    AiProcessingRecord,
    ChatConversation,
    ChatMessage,
    ChatMessageSource,
)
from theervu.modules.classification.models import IssueCategory
from theervu.modules.evidence.models import (
    EvidenceFile,
    EvidenceProcessingJob,
    ExtractedFact,
)
from theervu.modules.identity.models import (
    IdentityAuthenticationSession,
    IdentityGuestSession,
    IdentityPasswordResetToken,
    IdentityPermission,
    IdentityRole,
    IdentityRolePermission,
    IdentityUser,
    IdentityUserProfile,
    IdentityUserRole,
)
from theervu.modules.knowledge.models import (
    AuthorityDirectoryEntry,
    KnowledgeChunk,
    KnowledgeRule,
    KnowledgeRuleSource,
    KnowledgeSource,
    KnowledgeSourceReview,
    KnowledgeSourceVersion,
)
from theervu.modules.operations.models import (
    AuditLogEntry,
    SystemSetting,
    UserFeedback,
    UserNotification,
)
from theervu.modules.resolution.models import (
    ComplaintDraft,
    ComplaintDraftVersion,
    ResolutionActionPlan,
    ResolutionRuleExecution,
)

REGISTERED_DATABASE_MODELS = (
    IdentityUser,
    IdentityGuestSession,
    IdentityUserProfile,
    IdentityRole,
    IdentityPermission,
    IdentityRolePermission,
    IdentityUserRole,
    IdentityAuthenticationSession,
    IdentityPasswordResetToken,
    CaseRecord,
    CaseParty,
    CaseEvent,
    CaseIntakeDetail,
    CaseStatusHistory,
    IssueCategory,
    AuthorityDirectoryEntry,
    KnowledgeSource,
    KnowledgeSourceVersion,
    KnowledgeChunk,
    KnowledgeSourceReview,
    KnowledgeRule,
    KnowledgeRuleSource,
    EvidenceFile,
    EvidenceProcessingJob,
    ExtractedFact,
    ResolutionActionPlan,
    ResolutionRuleExecution,
    ComplaintDraft,
    ComplaintDraftVersion,
    ChatConversation,
    ChatMessage,
    ChatMessageSource,
    AiProcessingRecord,
    UserNotification,
    AuditLogEntry,
    SystemSetting,
    UserFeedback,
)
