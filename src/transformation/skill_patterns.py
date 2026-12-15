
SKILL_PATTERNS = {

    "Programming Languages": {
        "Python": r"\bpython\b",
        "Java": r"\bjava\b",
        "JavaScript": r"\bjavascript\b",
        "TypeScript": r"\btypescript\b",
        "C++": r"(?<!\w)c\+\+(?!\w)",
        "C#": r"(?<!\w)c#(?!\w)",
        "Go": r"\b(?:golang|go programming)\b",
        "Rust": r"\brust\b",
        "Scala": r"\bscala\b",
        "PHP": r"\bphp\b",
        "Ruby": r"\bruby\b",
        "SQL": r"\bsql\b"
    },

    "Data Engineering": {
        "Apache Spark": r"\b(?:apache spark|spark|pyspark)\b",
        "Apache Kafka": r"\b(?:apache kafka|kafka)\b",
        "Apache Airflow": r"\b(?:apache airflow|airflow)\b",
        "Hadoop": r"\bhadoop\b",
        "dbt": r"\bdbt\b",
        "Apache Flink": r"\b(?:apache flink|flink)\b",
        "Databricks": r"\bdatabricks\b",
        "Snowflake": r"\bsnowflake\b",
        "ETL": r"\betl\b",
        "ELT": r"\belt\b",
        "Data Warehousing": r"\bdata warehous(?:e|es|ing)\b",
        "Data Modeling": r"\bdata modell?ing\b",
        "Apache Beam": r"\bapache beam\b",
        "Apache NiFi": r"\b(?:apache nifi|nifi)\b"
    },

    "Databases": {
        "PostgreSQL": r"\b(?:postgresql|postgres)\b",
        "MySQL": r"\bmysql\b",
        "MongoDB": r"\bmongodb\b",
        "Redis": r"\bredis\b",
        "Cassandra": r"\b(?:apache cassandra|cassandra)\b",
        "DynamoDB": r"\bdynamodb\b",
        "Elasticsearch": r"\belasticsearch\b",
        "SQL Server": r"\bsql server\b",
        "BigQuery": r"\bbigquery\b",
        "Redshift": r"\b(?:amazon redshift|redshift)\b"
    },

    "Cloud and DevOps": {
        "AWS": r"\b(?:aws|amazon web services)\b",
        "Azure": r"\b(?:microsoft azure|azure)\b",
        "GCP": r"\b(?:gcp|google cloud platform|google cloud)\b",
        "Docker": r"\bdocker\b",
        "Kubernetes": r"\b(?:kubernetes|k8s)\b",
        "Terraform": r"\bterraform\b",
        "Jenkins": r"\bjenkins\b",
        "Git": r"\bgit\b",
        "GitHub Actions": r"\bgithub actions\b",
        "CI/CD": r"\bci\s*/\s*cd\b",
        "Linux": r"\blinux\b"
    },

    "Web Development": {
        "React": r"\breact(?:\.js|js)?\b",
        "Node.js": r"\bnode(?:\.js|js)\b",
        "Angular": r"\bangular\b",
        "Vue.js": r"\bvue(?:\.js|js)?\b",
        "FastAPI": r"\bfastapi\b",
        "Django": r"\bdjango\b",
        "Flask": r"\bflask\b",
        "Express.js": r"\bexpress(?:\.js|js)\b",
        "Spring Boot": r"\bspring boot\b",
        "REST API": r"\brest(?:ful)?\s+apis?\b",
        "GraphQL": r"\bgraphql\b",
        "HTML": r"\bhtml5?\b",
        "CSS": r"\bcss3?\b"
    },

    "AI and Machine Learning": {
        "Machine Learning": r"\bmachine learning\b",
        "Deep Learning": r"\bdeep learning\b",
        "PyTorch": r"\bpytorch\b",
        "TensorFlow": r"\btensorflow\b",
        "Scikit-learn": r"\b(?:scikit-learn|sklearn)\b",
        "Pandas": r"\bpandas\b",
        "NumPy": r"\bnumpy\b",
        "NLP": r"\b(?:nlp|natural language processing)\b",
        "LLM": r"\b(?:llms?|large language models?)\b",
        "RAG": r"\b(?:rag|retrieval.augmented generation)\b"
    },

    "Analytics and BI": {
        "Power BI": r"\bpower\s*bi\b",
        "Tableau": r"\btableau\b",
        "Excel": r"\b(?:microsoft excel|ms excel|excel)\b",
        "Looker": r"\blooker\b",
        "Data Visualization": r"\bdata visuali[sz]ation\b",
        "Data Analysis": r"\bdata analysis\b",
        "Streamlit": r"\bstreamlit\b"
    }
}
