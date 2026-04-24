from urllib.parse import quote

from pydantic import BaseModel, Field, computed_field


class MusicRecommendRequest(BaseModel):
    mood: str = Field(..., min_length=1)
    primary: str = Field(..., min_length=1)
    desired_outcome: str = Field(default="calm", min_length=1)


class TrackOut(BaseModel):
    title: str
    youtube_id: str
    note: str | None = None

    @computed_field  # type: ignore[prop-decorator]
    @property
    def youtube_watch_url(self) -> str:
        """Standard watch URL for the embedded video id."""
        return f"https://www.youtube.com/watch?v={quote(self.youtube_id, safe='')}"

    @computed_field  # type: ignore[prop-decorator]
    @property
    def youtube_music_url(self) -> str:
        """Opens the same video in YouTube Music (browser or app)."""
        return f"https://music.youtube.com/watch?v={quote(self.youtube_id, safe='')}"


class MusicRecommendResponse(BaseModel):
    mood: str
    primary: str
    desired_outcome: str
    tracks: list[TrackOut]


class MusicGenresResponse(BaseModel):
    moods: list[str]
    primaries: list[str]
    outcomes: list[str]


class MusicFromJournalOverrides(BaseModel):
    """Optional overrides when mapping the latest journal entry to a playlist."""

    desired_outcome: str | None = None


class MusicFromProfileOverrides(BaseModel):
    """Optional overrides when mapping the blended wellness profile to a playlist."""

    desired_outcome: str | None = None
