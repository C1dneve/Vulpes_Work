"""Importa todos os módulos ORM antes do Alembic inspecionar Base.metadata."""

from vulpes_work.modules.governance import models as _governance_models  # noqa: F401
from vulpes_work.modules.identity import models as _identity_models  # noqa: F401
from vulpes_work.modules.integrations import models as _integrations_models  # noqa: F401
from vulpes_work.modules.reviews import models as _reviews_models  # noqa: F401
from vulpes_work.modules.system import models as _system_models  # noqa: F401
from vulpes_work.modules.work import models as _work_models  # noqa: F401
from vulpes_work.modules.workspace import models as _workspace_models  # noqa: F401
