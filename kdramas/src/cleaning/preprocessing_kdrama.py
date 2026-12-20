import kagglehub
import pandas as pd
from helper import safe_parse_to_list, getDupes
import numpy as np
from pathlib import Path

path = kagglehub.dataset_download("zeynepesennur/the-ultimate-korean-drama-dataset-19692025")
YEAR_COLNAME = 'year'
EXCLUDED_GENRES = {'Game-Show', 'Reality-TV', 'Biography', 'Animation', 'Talk-Show', 'Documentary', 'News'}
STAFF_COLUMNS = ['writer', 'director', 'mainLead1', 'mainLead2']
ROLES = {
    'w': 'writer',
    'd': 'director',
    'a': 'actor'
}

DATA_DIR = "cleaned_data/"

def is_valid(child_df: pd.DataFrame, parent_df: pd.DataFrame, col_name: str) -> bool:
  return child_df[col_name].isin(parent_df[col_name]).all() == True

## SHOW YEAR CLEANING
def cleanYear(df: pd.DataFrame) -> pd.DataFrame:
  if YEAR_COLNAME in df.columns:
    return df
  df['startYear'] = pd.to_numeric(df['startYear'], errors='coerce')

  #checked that all values coerced into NaN are true null values.
  indices_preClean = originalDf['dramaId'][originalDf['startYear'].isna() == True]
  indices_postClean = df['dramaId'][df['startYear'].isna() == True]
  cleanedIdx = [i for i in indices_postClean if i not in indices_preClean]

  #Use startYear as the release year, thereon called "year". End year is not of interest here.
  df = df.rename(columns={"startYear": YEAR_COLNAME})
  print(len(df['year'])) #3550

  #MAR -> year of release. Delete row-wise values with missing years (<5% and difficult to conduct imputation simple or complex
  #=> kdramas of various types can be released all the time)
  df = df.dropna(subset = ['year'], axis=0)
  print(sum(df['year'].isna())) #verified that no more null values remain in df
  print(len(df['year'])) #3386

  #Filter for desired years
  df = df[(df['year'] >= 2016) & (df['year'] <= 2025)]
  return df

## VOTES CLEANING
def cleanVotes(df: pd.DataFrame) -> pd.DataFrame:
  print(sum(df['votes'].isna()))

  #verified that the only char value used in votes is 'K'
  df['votes'] = df['votes'].astype(object)
  withKRows = df['votes'].astype(str).str.contains('K')
  df.loc[withKRows, 'votes'] = df.loc[withKRows, 'votes'].str.rstrip('K').astype(float) * 1e3

  df['votes'] = pd.to_numeric(df['votes'], errors='coerce')

  indices_preClean = originalDf[originalDf['votes'].isna()]['dramaId']
  indices_postClean = df[df['votes'].isna()]['dramaId']
  nullVotesRow = [i for i in indices_postClean]
  nullVotesRow = df[df['dramaId'].isin(nullVotesRow)]

  ## From charts, we realise that the missingness trend is similar to the negative of votes median general trend => potential MNAR case.
  # print(nullVotesRow['year'].value_counts().sort_index().plot(kind='line'))
  # ax = df.groupby('year', as_index=False)[['votes']].median().plot(x = 'year', y = 'votes', kind='line')

  #create indicator for rows with missing votes.
  df['hasVotes'] = ~ df['votes'].isna()
  return df

#AVERAGE RATING CLEANING
def cleanRating(df: pd.DataFrame) -> pd.DataFrame:
  df['rating'] = pd.to_numeric(df['rating'], errors = 'coerce')
  nullRatingRows = df[df['rating'].isna()]
  ax1 = nullRatingRows['year'].value_counts().sort_index().plot(kind='line')
  ax2 = df.groupby('year')['rating'].median().plot(kind='line')
  print(df['year'].transform('log').corr(df['rating'])) #No correlation found between year and ratings' presence
  print(sum(df[df['rating'].isna()]['votes'].isna()) == sum(df['rating'].isna())) #True that all rows with votes absent also has ratings absent.
  df['hasRating'] = ~ df['rating'].isna() #include indicator for missingRatings
  return df

#GENRE CLEANING
def cleanGenres(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
  #create genre-title pair table
  genresTitle = df[['dramaId', 'genres']].copy(deep=True)
  genresTitle['genres'] = genresTitle['genres'].replace(r"['\\N']", np.nan) #can be written better probably
  genresTitle['genres'] = genresTitle['genres'].replace(r"\\N", np.nan)
  genresTitle['genres'] = genresTitle['genres'].apply(lambda row: [g.strip() for g in (row).split(',') if g.strip()])
  genresTitle = genresTitle.explode('genres')
  genresTitle['genres'] = genresTitle['genres'].replace(r'\N', "Null")

  #remove unwanted genres from genre-title and store the indices.
  genreTitleIdxToRemove =  genresTitle[genresTitle['genres'].isin(EXCLUDED_GENRES)].index
  dramaIdRemoveSet = set(genresTitle[genresTitle['genres'].isin(EXCLUDED_GENRES)]['dramaId'])

  #Drop dramaIdxToRemove from drama table and drop GTIdxToRemove from GT table
  genresTitle = genresTitle.drop(genreTitleIdxToRemove, axis=0)
  df = df[~df['dramaId'].isin(dramaIdRemoveSet)]
  print((genresTitle['genres']).value_counts())

  if is_valid(genresTitle, df, 'dramaId'):
    return df, genresTitle
  else:
    invalid_rows = df['dramaId'][~genresTitle['dramaId'].isin(df['dramaId'])].to_list()
    raise Exception("The indices: ", invalid_rows, "are found in genresTitle and are invalid foreign keys.")

def buildStaff(df: pd.DataFrame) -> pd.DataFrame:
  df[STAFF_COLUMNS] = df[STAFF_COLUMNS].replace(r"['\\N']", "Unknown")
  df[STAFF_COLUMNS] = df[STAFF_COLUMNS].fillna("Unknown")
  staff = pd.DataFrame()

  writer = df[['dramaId', 'writer']].copy(deep=True)
  writer['writer'] = writer['writer'].apply(safe_parse_to_list)
  writer = writer.explode('writer')
  writer['role'] = ROLES['w']
  writer = writer.rename(columns={'writer': 'name'})
  staff = pd.concat([staff, writer], axis = 0, ignore_index = True)  #add writer to concat
  staff.head()
  director = df[['dramaId', 'director']].copy(deep=True)
  director['director'] = director['director'].apply(safe_parse_to_list)
  director = director.explode('director')
  director['role'] = ROLES['d']
  director = director.rename(columns={'director': 'name'})
  staff = pd.concat([staff, director], axis = 0, ignore_index = True) #add director to concat

  #rebuild mainLead
  mainLead1 = df[['dramaId', 'mainLead1']].copy(deep=True).rename(columns={'mainLead1': 'name'})
  mainLead2 = df[['dramaId', 'mainLead2']].copy(deep=True).rename(columns={'mainLead2': 'name'})
  actors = pd.concat([mainLead1, mainLead2], axis = 0, ignore_index = True)
  actors = actors.drop_duplicates(ignore_index=True)
  actors['role'] = ROLES['a']
  staff = pd.concat([staff, actors], axis = 0, ignore_index = True)
  return staff

def cleanStaff(staff: pd.DataFrame) -> pd.DataFrame:
  # Few number of unknown IMDB identifiers for the individuals => I will manually search and fetch
  unknownNameRows = staff[staff['name'].str.startswith('nm17')]
  unknown_names_dict = dict.fromkeys(list(unknownNameRows['name']))
  unknown_names_dict['nm17384002'] = 'Yoo Ki-Seong'
  unknown_names_dict['nm17686987'] = 'Cho Yu-jin'
  unknown_names_dict['nm17675462'] = 'Kang Tae-kyung'
  unknown_names_dict['nm17729812'] = 'Ji Hyeon Jeon'
  unknown_names_dict['nm17729856'] = 'Nam Geon'
  unknown_names_dict['nm17779801'] = 'Junghoon LEE'

  staff.loc[unknownNameRows.index, :] = staff.loc[unknownNameRows.index, :].apply(
      lambda row: row.replace(row['name'], unknown_names_dict[row['name']]),
      axis=1,
  ) #have to add axis = 1 for it to read line by line

  staff['name'] = staff.loc[:, 'name'].str.replace('-', ' ').str.title()

  staff = staff.drop_duplicates()

  #do fuzzy checks

  ## Usually if a person dual roles, they dual role within the same film => Taking up the same role within the same film likely suggests duplicates
  # check that, for a title + role combination, names do not seem similar
  drama_role_pairs = staff[['dramaId', 'role']].copy(deep=True)

  #i want to check the duplicates
  dupe_DR_pairs = drama_role_pairs[drama_role_pairs.duplicated(keep=False)]
  indices_dupe_pairs = dupe_DR_pairs.index
  #check dupes for writer and director separated by roles
  writer_dupes = staff.loc[indices_dupe_pairs, :].loc[staff['role'] == ROLES['w']]
  writer_results = {'pair': [], 'ratio': [], 'jw': []}
  director_dupes = staff.loc[indices_dupe_pairs, :].loc[staff['role'] == ROLES['d']]
  dir_results = {'pair': [], 'ratio': [], 'jw': []}

  wr = getDupes(writer_dupes, writer_results)
  dr = getDupes(director_dupes, dir_results)

  # we retrieve the top 10% fuzz value pairs => giving an approx ~10% sig level, where it likely does not belong if scores > 90th percentile (CLT normal approx)
  # Question for myself to answer: If given more data and more time, how would you cross check the names even more? => LIMITATION #1
  suspected_wr_dupes = wr[(wr['ratio'] > wr['ratio'].quantile(0.90)) & (wr['jw'] > wr['jw'].quantile(0.90))]
  verified_wr_dupes = [
      ('Im Sang Choon', 'Lim Sang Chung', 2),
      ('Jo Ui Seok', 'Ui Seok Cho', 193),
      ('Oh Ga Kyu', 'Oh Ga Gyu', 993),
      ('Ha Eun Shin', 'Haeun Sin', 1701)
  ]

  suspected_dr_dupes =  dr[(dr['ratio'] > dr['ratio'].quantile(0.90)) & (dr['jw'] > dr['jw'].quantile(0.90))]
  verified_dr_dupes = [('Jeon Chang Geun',' Chang Geun Jun', 1208), ('Chung Dong Yoon', 'Jeong Dong Yun', 61), ]
  dupes = verified_dr_dupes + verified_wr_dupes

  for n1, n2, dramaId in dupes:
    staff = staff.drop(staff[(staff['dramaId'] == dramaId) & (staff['name'] == n1)].index)

  staff[staff['dramaId'].isin([2,193,993,1701,1208,61])] #verified that all duplicates have been dropped

  if is_valid(staff, df, 'dramaId'):
      return staff
  else:
    invalid_rows = df['dramaId'][~staff['dramaId'].isin(df['dramaId'])].to_list()
    raise Exception("The indices: ", invalid_rows, "are found in staff and are invalid foreign keys.")

def download_data(list_df: list[tuple[str, pd.DataFrame]]) -> None:
  for name,df in list_df:
    path = Path(DATA_DIR+name).with_suffix(".xlsx")
    df.to_excel(path, index=False)

## EXTRACT AND TRANSFORM
if __name__ == '__main__':
  df = pd.read_csv(path + "/kdramas.csv")
  df['id'] = df.index
  originalDf = df.copy(deep=True)
  originalDf['id'] = originalDf.index
  df = df.rename(columns={'id': 'dramaId'})
  originalDf = originalDf.rename(columns={'id': 'dramaId'})
  main_drop_columns = []

  df = cleanYear(df)
  df = cleanVotes(df)
  df = cleanRating(df)
  df, genres = cleanGenres(df)
  staff = cleanStaff(buildStaff(df))
  main_drop_columns.append('endYear')
  main_drop_columns.append('genres')
  main_drop_columns += STAFF_COLUMNS

  #runtime checked and shown to have >50% null values and missingness has no significant correlation with other variables
  #from own knowledge, runtime have been consistently at ~60minutes over the years due to broadcasting structure. => likely few variation
  main_drop_columns.append('runtimeMinutes')

  unused_columns = ['image_url']
  drama = df.drop(columns=main_drop_columns+unused_columns)
  download_data([
    ("drama.xlsx", drama),
    ("genre.xlsx", genres),
    ("staff.xlsx", staff)
  ])

def checkRuntime(df: pd.DataFrame) -> None:
  df[df['runtimeMinutes']==r'\N']['year'].value_counts().reset_index().sort_index().plot(x = 'count', y = 'year', kind='scatter')
  df[df['runtimeMinutes']==r'\N']['rating'].value_counts().reset_index().sort_index().plot(x = 'count', y = 'rating', kind='scatter')
  df[df['runtimeMinutes']==r'\N']['votes'].transform('log').value_counts().reset_index().sort_index().plot(x = 'count', y = 'votes', kind='scatter')
  # No trends observed from scatter plots of number of missing runtimeMinutes against every other numerical category.
  # Mostly evenly distributed scatter plots, where high and low counts can occur at different points of the numerical column values.
  df['runtimeMinutes'] = df['runtimeMinutes'].replace(r'\N', np.nan)
  print(sum(df['runtimeMinutes'].isna())) #929
  len(df) #1682
  # More than half of the values of episodes count are missing. Could be due to insufficient data in original source (i.e. when scraping IMDB)
  # Since runtimeMinutes is often 60 minutes (most Kdramas have a runtime of one hour given korean broadcasting standards), I believe the
  # column would not be significantly beneficial too.