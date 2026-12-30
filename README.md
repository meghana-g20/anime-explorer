# What Should I Watch Tonight? An Anime Explorer

An interactive web app that helps you pick an anime based on your mood, and shows what the data says about which genres are biggest and best rated. Built with Python, pandas, Plotly, and Streamlit.

**Live app:** https://anime-explorer-by-mood.streamlit.app/

## The question

What should I watch tonight, and which genres do people rate highly and actually watch?

## What the app does

- **Filter by mood:** genre (pick one or several), type (TV, Movie, OVA, ONA, Special), minimum score, episode range, minimum popularity, release year (1960 onward), and options to hide sequels or include ongoing series
- **Surprise me:** one click picks a random show from your current matches and shows its poster, details, and a link to its MyAnimeList page
- **Ranked results table:** sort by score, episodes, year, or popularity, and choose how many rows to show
- **Score vs. popularity chart:** every show matching your filters, colored by type. The top-left corner shows high scores from small audiences, which are fun to explore but less reliable
- **Genre showdown:** a bubble chart of the top 10 genres, ranked by number of shows, average score, or typical show popularity. Bubble size shows total viewers, and a genre needs at least 20 shows to be ranked

## Data

[Anime Recommendation Database 2020](https://www.kaggle.com/hernan4444/anime-recommendation-database-2020) on Kaggle, specifically `anime.csv`: 17,562 anime from MyAnimeList with genres, type, episodes, scores, and viewer counts. Cover art is fetched live from AniList.

## Data cleaning and design decisions

- Scores and episode counts were stored as text with "Unknown" placeholders, so I converted them to numbers
- Removed shows with no score (5,141 of 17,562) and shows missing genres or release dates
- Excluded music videos and shows that started airing before 1960
- Removed adult-only titles (tagged Hentai) and hid a couple of niche or suggestive genre labels (Cars, Ecchi)
- Added a minimum popularity filter, because shows with very few viewers can have unreliable scores (the smallest in the data has 172 members)
- Pulled the release year from the air dates and flagged **ongoing** series (episode count unknown, air dates ending in "?"). They stay in the data but are hidden by default, since they have no final episode count
- Flagged **likely sequels and extras** from title patterns (such as "2nd Season", "Part 2", "OVA", "Special", "Recap"), so the default view only shows shows you can start from episode 1
- Split each show's genre text into a list, so a show counts toward every genre it is tagged with
- Rows after cleaning: 10,144
- **What I dropped, and why:** I first built a "completion rate" ranking (completed ÷ completed + dropped). It was misleading, because it ignores viewers who are still watching, so shows airing when the data was collected looked unfinished. I removed it rather than present a number I couldn't trust. I also removed a "total audience" ranking, since it produced the same chart as "number of shows"

## Key findings

- **Highest-rated genre:** Mystery, with an average score of 7.13 (among shows with at least 5,000 members).
- **Biggest genre:** Comedy has the most shows.
- **Popularity and score:** More popular shows tend to score slightly higher, but the spread is wide.
- **Small audiences are noisy:** The top-left corner of the score-vs-popularity chart is mostly small-audience, non-TV Chinese and children's shows. With so few ratings, their high scores are less reliable, so I treat them as curiosities, not recommendations.

## Tech stack

Python, pandas (cleaning and analysis), Plotly (charts), Streamlit (app)

## Run it yourself

1. Install the packages: `pip install -r requirements.txt`
2. Make sure `anime.csv` is in an `archive` folder next to `app.py` (it is included in this repo)
3. Start the app: `python -m streamlit run app.py`

## Limitations

- The data is from 2020, so newer shows are missing, and scores come from MyAnimeList users, a self-selected audience
- Sequel detection works from titles, so it can miss a sequel with a different name (for example, *Kimi ga Nozomu Eien: Next Season*) and occasionally flags a standalone show (for example, *Stratos 4*)
- Ongoing series have no final episode count, so the episode filter doesn't apply to them
- Genre tags are assigned by MyAnimeList, and one show can have several
- Scores are a 2020 snapshot, so they differ somewhat from today's MyAnimeList scores
- Posters depend on AniList being reachable. The app works without them

## Credits

Data from Kaggle (Hernan4444) and MyAnimeList. Cover art via AniList. The Kaggle dataset is released under CC0 (public domain). Fonts: Bebas Neue and DM Sans from Google Fonts.

## Built with AI

I used Claude (Anthropic) to help plan the project, write and debug code, and refine the design. I reviewed the code and checked the app's results myself by comparing three shows against their MyAnimeList pages. Episode counts and release years matched. Scores differed slightly, which is expected because the data is a snapshot from 2020 and MyAnimeList scores keep changing.

## Next steps

- Add movies and TV shows, with a content-type dropdown
- Add a deeper sequel check using prequel and sequel links from an anime database

## About me

Meghana Gollapalli | MS in Business Analytics, UMass Amherst | [LinkedIn](https://linkedin.com/in/meghgoll)
