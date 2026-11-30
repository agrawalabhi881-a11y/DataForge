"""Rule-based synthetic vulnerable and secure code generator.

Produces small, educational, fictional Python code snippets illustrating common
security weaknesses (e.g. SQL injection, unsafe input handling) and their secure counterparts.
"""

from typing import Any, Dict, List, Optional, Tuple

from dataforge.common.base import BaseGenerator
from dataforge.common.schemas import DataType, GenerationMethod, SyntheticRecord


class CodeGenerator(BaseGenerator):
    """Rule-based generator for synthetic secure and vulnerable Python code snippets.

    Provides paired educational examples of unsafe programming patterns
    and their secure remediations.
    """

    SUPPORTED_LABELS = ("vulnerable", "secure")

    # Code templates: (vulnerability_type, vulnerable_code, secure_code, vuln_explanation, secure_explanation)
    TEMPLATES: List[Tuple[str, str, str, str, str]] = [
        (
            "sql_injection",
            (
                "def get_user_profile(db_cursor, username: str):\n"
                "    # INSECURE: Direct f-string concatenation creates SQL injection risk\n"
                "    query = f\"SELECT id, username, email FROM users WHERE username = '{username}'\"\n"
                "    db_cursor.execute(query)\n"
                "    return db_cursor.fetchone()"
            ),
            (
                "def get_user_profile(db_cursor, username: str):\n"
                "    # SECURE: Parameterized query isolates user input from SQL execution\n"
                "    query = \"SELECT id, username, email FROM users WHERE username = %s\"\n"
                "    db_cursor.execute(query, (username,))\n"
                "    return db_cursor.fetchone()"
            ),
            "Direct string concatenation into SQL query permits SQL injection attacks.",
            "Parameterized queries pass data separately from SQL logic, neutralizing SQL injection.",
        ),
        (
            "sql_injection",
            (
                "def search_products(db_cursor, category: str):\n"
                "    # INSECURE: String addition allows query structure modification\n"
                "    query = \"SELECT * FROM items WHERE category = '\" + category + \"'\"\n"
                "    db_cursor.execute(query)\n"
                "    return db_cursor.fetchall()"
            ),
            (
                "def search_products(db_cursor, category: str):\n"
                "    # SECURE: Safe placeholder parameters prevent query tampering\n"
                "    query = \"SELECT * FROM items WHERE category = %s\"\n"
                "    db_cursor.execute(query, (category,))\n"
                "    return db_cursor.fetchall()"
            ),
            "Unsanitized string addition allows attackers to escape the quote delimiter and alter query logic.",
            "Database drivers safely escape and bind parameters when using placeholder syntax.",
        ),
        (
            "unsafe_input_handling",
            (
                "import os\n\n"
                "def ping_host(host_ip: str):\n"
                "    # INSECURE: Untrusted user input passed directly to the system shell\n"
                "    command = f\"ping -c 1 {host_ip}\"\n"
                "    return os.system(command)"
            ),
            (
                "import ipaddress\n"
                "import subprocess\n\n"
                "def ping_host(host_ip: str):\n"
                "    # SECURE: Strict input validation and non-shell argument list\n"
                "    ipaddress.ip_address(host_ip)  # Raises ValueError if format is invalid\n"
                "    return subprocess.run([\"ping\", \"-c\", \"1\", host_ip], shell=False, check=True)"
            ),
            "Unchecked inputs concatenated into shell commands permit arbitrary command injection.",
            "Validating input structure and invoking binaries via argument lists (shell=False) blocks injection.",
        ),
        (
            "unsafe_input_handling",
            (
                "def read_report(filename: str) -> str:\n"
                "    # INSECURE: Unchecked filename allows directory traversal (e.g. ../../etc/passwd)\n"
                "    with open(f\"/var/log/reports/{filename}\", \"r\") as f:\n"
                "        return f.read()"
            ),
            (
                "from pathlib import Path\n\n"
                "def read_report(filename: str) -> str:\n"
                "    # SECURE: Resolves path and restricts file access strictly to safe directory\n"
                "    base_dir = Path(\"/var/log/reports\").resolve()\n"
                "    target_path = (base_dir / filename).resolve()\n"
                "    if not target_path.is_relative_to(base_dir):\n"
                "        raise ValueError(\"Unauthorized path access detected\")\n"
                "    with open(target_path, \"r\") as f:\n"
                "        return f.read()"
            ),
            "Direct path interpolation allows directory traversal payloads using '../' characters.",
            "Resolving absolute paths and asserting containment within the base directory prevents path traversal.",
        ),
    ]

    def __init__(self, seed: Optional[int] = None) -> None:
        """Initialize the CodeGenerator.

        Args:
            seed: Optional integer seed for reproducible generation.
        """
        super().__init__(
            data_type=DataType.CODE,
            generation_method=GenerationMethod.RULE_BASED,
            seed=seed,
        )
        self._record_counter = 0

    def set_seed(self, seed: Optional[int]) -> None:
        """Set or reset the random seed and counter."""
        super().set_seed(seed)
        self._record_counter = 0

    def generate(
        self,
        label: Optional[str] = None,
        vulnerability_type: Optional[str] = None,
        **kwargs: Any,
    ) -> SyntheticRecord:
        """Generate a single SyntheticRecord containing a Python code snippet.

        Args:
            label: Target label ('vulnerable' or 'secure').
                   If None, one is picked at random.
            vulnerability_type: Optional filter ('sql_injection' or 'unsafe_input_handling').
            **kwargs: Additional parameters (ignored or passed through).

        Returns:
            A validated SyntheticRecord containing code snippet metadata.

        Raises:
            ValueError: If an unsupported label or vulnerability_type is specified.
        """
        if label is None:
            chosen_label = self.rng.choice(self.SUPPORTED_LABELS)
        else:
            chosen_label = str(label).lower().strip()
            if chosen_label not in self.SUPPORTED_LABELS:
                raise ValueError(
                    f"Unsupported label '{label}'. Supported labels are: {self.SUPPORTED_LABELS}"
                )

        candidate_templates = self.TEMPLATES
        if vulnerability_type is not None:
            v_type = str(vulnerability_type).lower().strip()
            candidate_templates = [t for t in self.TEMPLATES if t[0] == v_type]
            if not candidate_templates:
                raise ValueError(
                    f"Unsupported vulnerability_type '{vulnerability_type}'. "
                    f"Available types: {list(set(t[0] for t in self.TEMPLATES))}"
                )

        selected_template = self.rng.choice(candidate_templates)
        vuln_type, vuln_code, sec_code, vuln_exp, sec_exp = selected_template

        if chosen_label == "vulnerable":
            code_sample = vuln_code
            explanation = vuln_exp
        else:
            code_sample = sec_code
            explanation = sec_exp

        self._record_counter += 1
        record_id = f"code-{self._record_counter:06d}"

        metadata: Dict[str, Any] = {
            "vulnerability_type": vuln_type,
            "programming_language": "python",
            "code_sample": code_sample,
            "security_explanation": explanation,
            "record_counter": self._record_counter,
            "seed": self.seed,
        }

        return SyntheticRecord(
            record_id=record_id,
            data_type=self.data_type,
            label=chosen_label,
            generation_method=self.generation_method,
            metadata=metadata,
        )
