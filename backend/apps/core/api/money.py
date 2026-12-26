"""Amounts as the API takes them: no longer than their column. SQLite would store a longer
one and then fail to read it – and with it the whole list it is in."""

from decimal import Decimal
from typing import Annotated

from pydantic import Field

# What a column of 8 digits, 2 of them decimals, holds.
Price = Annotated[Decimal, Field(ge=Decimal("-999999.99"), le=Decimal("999999.99"))]
# The same for 10 digits.
Worth = Annotated[Decimal, Field(ge=Decimal("-99999999.99"), le=Decimal("99999999.99"))]
