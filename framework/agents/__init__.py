# Import all agent subpackages so their @register decorators fire at import time.
# The registry is populated as a side-effect of these imports.
import framework.agents.extraction  # noqa: F401
import framework.agents.transform   # noqa: F401
import framework.agents.load        # noqa: F401
import framework.agents.qa          # noqa: F401
