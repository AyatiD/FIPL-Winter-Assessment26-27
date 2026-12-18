import pandas as pd

df = pd.read_json("data/tickets/past_tickets.json")

print("Tickets per module:")
print(df["module"].value_counts(dropna=False))

print("\nResolved by role:")
print(df["resolved_by_role"].value_counts())

print("\nSolutions mentioning developer-only:",
      df["solution"].str.contains("Assigned developer only", na=False).sum())

print("\nMost common error codes:")
print(df["error_codes"].explode().value_counts().head(15))