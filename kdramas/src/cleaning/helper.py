# helper functions
import ast
import rapidfuzz
from itertools import combinations
import pandas as pd

def safe_parse_to_list(val):
  if isinstance(val, (list, tuple, set)):
        return list(val)
  if pd.isna(val):
      return []
  try:
      parsed = ast.literal_eval(str(val))
      # If it evaluated to a list/tuple/set, convert to list
      if isinstance(parsed, (list, tuple, set)):
          return list(parsed)
      # If it evaluated to a single string, int, etc., wrap it in a list
      return [parsed]
  except (ValueError, SyntaxError):
      # Fallback for unquoted plain text like "python"
      clean_val = str(val).strip()
      return [clean_val] if clean_val else []

def getDupes(dupe_df:pd.DataFrame, dupe_dict: dict) -> pd.DataFrame:
  if not set(dupe_dict.keys()).issubset({'pair', 'ratio', 'jw'}):
    raise ValueError("Expected keys ['pair', 'ratio', 'jw'] are not found in input dictionary.")
  for dramaId, grp_df in dupe_df.groupby('dramaId'):
    names = list(grp_df['name'])

    for i, j in combinations(names, 2):
      dupe_dict['pair'].append((i,j, dramaId))
      dupe_dict['ratio'].append(rapidfuzz.fuzz.token_ratio(i,j))
      dupe_dict['jw'].append(rapidfuzz.distance.JaroWinkler.similarity(i,j))
  res = pd.DataFrame(dupe_dict)
  return res