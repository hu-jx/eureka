## Introduction
Using the [Ultimate Korean Drama Dataset](https://www.kaggle.com/datasets/zeynepesennur/the-ultimate-korean-drama-dataset-19692025?resource=download) found on Kaggle, I conducted data analysis and consolidated visualisations to show how key features changed across popular shows, thereby identifying rising trends among popular shows.

## **Approach**

1)  **Cleaning**

I started off with using Python for cleaning the dataset. This involved encoding string values into numerical ones and ensuring that the string values (such as for names of people) were of the same format – no hyphens and capitalised at every word. For some columns with list-like string such as genres and all staff member columns, I created separate tables, genres and staff, to prevent data duplication across a large number of columns. This helped to ensure that there was one source of truth for all drama titles, with one unique title per row, while allow for the other data on genres and staff members to not be lost.

A large part of data cleaning also involved identifying reasons for and handling missingness of data. By making rough data visualisations of how the missingness changed over the years and different titles, I categorised the type of missingness for each column and handled them accordingly. I also took into consideration the importance of each column and the potential consequences for missing values in each column.

For example, in the ‘Year’ column, I found that the rows with missing year values made up \<5% of the total dataset size, and ‘Year’ was a crucial column in this context, being the key column of consideration when creating the desired sample. Hence, I dropped all rows with missing year values to ensure a comprehensive dataset when carving out the desired sample too.

In another case, for the ‘votes’ column, I found that there was a general trend between years and the number of missing values for votes across the years (with later years having a greater number of missing votes values). With this trend in consideration, I decided to treat the missing values in ‘votes’ to be not missing at random, and created a separate indicator for whether votes were present or not. No imputation was done to prevent potential influence on later data visualisations. Similarly, I found that every ‘rating’ column had no ‘votes’ value as well, and thus created an indicator for missing rating values too. While possible, dropping the full rows was not done here as it would have resulted in a substantial loss of dataset (\>10%), leading to other data such as the trends of genres and staff members being lost as well.

2)  **Metrics**

Two primary metrics was used – popularity index and the bayesian average hit rate.\
Popularity index measured the popularity of a singular show based on both votes and IMDB rating. It is defined as $$LOG(votes) \* rating$$

The log transformation was done to minimise impact of higher votes for earlier dramas and to minimise the impact of vote-bombing by fans, which was a potential problem given that some K-Dramas involved idols who have stronger fanbases. I believe that popularity should signal both visibility and some level of quality as reflected by the formula, wherein a highly visible but low-quality show should not be deemed as popular – it could be, instead, famous for being bad, for example.

Using the popularity index, I defined a popular show to be one which had a popularity index within the top 10% of values.

Bayesian average hit rate per staff member measured the Bayesian average fraction of popular shows which a staff member participated in. This was used to show how the individual staff members’ rate of being in popular shows varied between others who held the same role as themselves. It was a value given by the below formula:\
*⇒ (total number of popular shows a staff member participated in +C \* 0.1) / total number of shows a person participated in overall + C).*\
The smoothing constant C was the median number of popular shows per staff member based on the role of consideration.

3)  Visualisations

Assess the full workbook at <https://public.tableau.com:9443/views/kdrama_visualisations/keypopularityfeatures?:language=en-GB&:sid=&:redirect=auth&:display_count=n&:origin=viz_share_link>

The final summary dashboard created was: ![](visualisations/final_dashboard.png)

To provide context to the problem, I showed how drama popularity changed over the years, taking into consideration the votes and rating. We see a rising trend in popularity of dramas over the years, as we initially expected.

I sought to identify two key characteristics of considerations: Genre and actors.

Genre helped to encapsulate a big-picture snapshot of a show. I saw rising trends among action dramas. Meanwhile, the trendline for drama and romance dramas remained relatively constant, suggesting a strong demand for main character storytelling-based shows and shows with romantic tropes.

With the fanbase influence of actors, I selected the characteristic because I believed that actors who were popular were more likely to be in repeated popular shows as well, as evidenced by how the hit rate across the top 5% of actors were found to have been involved in more than 1 popular show. I also wanted to show the actors’ whose hit rate grew the most over time, wherein I identified actors who showed the greatest increase in their hit rate between the first half of the decade (2016 to 2020) and the second half (2021 to 2025).

## **Limitations**

1)  Data limitations

With insufficient data on individual person’s popularity, such as other factors like volume of search for the person’s name during drama press releases or forum comments on specific drama-related threads, it was difficult to identify how the popularity of a singular individual could have influenced the popularity of a show.

This led to a change in goals of the dashboard to instead highlight the trends of characteristics of popular shows, rather than identifying what contributed to a popular show.

The insufficient data also led to difficulties in deduplicating names when cleaning the dataset, given that Korean names had different ways of romanisation. The fix for this was to create a list of suspected duplicated names using rapidfuzz’s token set ratio (given similar alphabet usage across romanisation forms) and the Jaro-Winkler’s similarity score (given that the start and end of names was often similar among Korean names). The list was then further filtered to identify true duplicates via manual verification.

2)  Genre chart trends

As the dataset contained a large number of dramas that held more than one genre, it lead to there being differing total percentages across all genres across different years. This was because in some years, there were often a greater number of dramas with more than one genre amongst the most popular shows whereas in others, the number of genres per show could have been lower.
