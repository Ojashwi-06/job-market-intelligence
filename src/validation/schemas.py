
from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    field_validator,
    model_validator
)


class JobSchema(BaseModel):

    model_config = ConfigDict(
        extra="ignore",
        str_strip_whitespace=True,
        strict=True,
        allow_inf_nan=False
    )

    # Required fields
    guid: str = Field(min_length=1)
    title: str = Field(min_length=1)
    companyName: str = Field(min_length=1)
    companySlug: str = Field(min_length=1)
    description: str = Field(min_length=1)
    pubDate: int = Field(gt=0)
    applicationLink: str = Field(min_length=1)

    # Optional employment details
    employmentType: str | None = None

    # Optional salary information
    minSalary: float | None = Field(default=None, ge=0)
    maxSalary: float | None = Field(default=None, ge=0)
    salaryPeriod: str | None = None
    currency: str | None = None

    # Optional expiry date
    expiryDate: int | None = Field(default=None, gt=0)

    # Nested fields
    seniority: list[str] = Field(default_factory=list)
    locationRestrictions: list[str] = Field(default_factory=list)
    timezoneRestrictions: list[float] = Field(default_factory=list)
    categories: list[str] = Field(default_factory=list)
    parentCategories: list[str] = Field(default_factory=list)

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value):
        if value is not None:
            return value.upper()
        return value

    @model_validator(mode="after")
    def validate_salary_range(self):

        if (
            self.minSalary is not None
            and self.maxSalary is not None
            and self.minSalary > self.maxSalary
        ):
            raise ValueError(
                "Minimum salary cannot exceed maximum salary."
            )

        return self
