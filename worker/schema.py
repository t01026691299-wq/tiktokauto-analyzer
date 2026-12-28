"""Strict Pydantic v2 schemas for multimodal video analysis against the 15-image Viral Roblox rubric."""

from __future__ import annotations

from pydantic import BaseModel, Field

PRIORITY_CATEGORIES = [
    "Roblox Rich vs Poor Stories",
    "Roblox Mystery Stories",
    "Roblox Secret Wealth Stories",
    "Roblox Family Stories",
    "Roblox Funny Stories",
    "Roblox Cartoon Adventure Stories",
    "Other",
]

RETENTION_TRIGGERS = [
    "Surprise",
    "Mystery",
    "Discovery",
    "Emotional moment",
    "Wealth upgrade",
    "Secret reveal",
    "Unexpected problem",
    "Unexpected opportunity",
]

BANNED_CHARACTER_SHORTHANDS = [
    "same character",
    "same appearance",
    "same outfit",
    "same boy",
    "same girl",
]


class StoryBeats(BaseModel):
    setup: str = Field(description="Opening setup and world premise.")
    conflict: str = Field(description="Inciting incident or core conflict.")
    escalation: str = Field(description="How tension or stakes escalate.")
    twist: str = Field(description="Key twist, secret reveal, or surprise turn.")
    ending_payoff: str = Field(description="Final payoff, resolution, or cliffhanger.")


class ContentSafetyAndCategory(BaseModel):
    primary_category: str = Field(
        description="Best match from: Roblox Rich vs Poor Stories, Roblox Mystery Stories, "
        "Roblox Secret Wealth Stories, Roblox Family Stories, Roblox Funny Stories, "
        "Roblox Cartoon Adventure Stories, or Other."
    )
    secondary_categories: list[str] = Field(default_factory=list)
    story_title_guess: str = Field(description="Short viral story title matching the video.")
    one_line_story_description: str = Field(description="One-line story description.")
    family_friendly: bool
    kid_safe: bool
    advertiser_friendly: bool
    original: bool
    emotionally_engaging: bool
    watch_time_retention_optimized: bool
    score: int
    notes: str


class VisualStyleLockAudit(BaseModel):
    roblox_3d_animation: bool
    bright_colorful_environments: bool
    soft_cinematic_lighting: bool
    soft_shadows: bool
    high_quality_rendering: bool
    cartoon_visuals: bool
    family_friendly_presentation: bool
    roblox_avatars_only: bool
    has_realistic_humans: bool = Field(description="FORBIDDEN violation if true.")
    has_celebrity_likenesses: bool = Field(description="FORBIDDEN violation if true.")
    has_live_action_visuals: bool = Field(description="FORBIDDEN violation if true.")
    has_graphic_content: bool = Field(description="FORBIDDEN violation if true.")
    score: int
    notes: str


class CharacterProfile(BaseModel):
    name_or_role: str
    hair_style: str
    hair_color: str
    eye_color: str
    face_style: str
    facial_expression_style: str
    clothing_colors: str
    shoes: str
    accessories: str
    body_proportions: str
    full_appearance_prompt: str = Field(
        description="Complete standalone Roblox avatar visual description repeatable in every scene prompt. "
        "NEVER use 'same character', 'same appearance', 'same outfit', 'same boy', or 'same girl'."
    )
    consistent_throughout: bool
    inconsistency_notes: str


class CharacterConsistencyAudit(BaseModel):
    characters: list[CharacterProfile] = Field(default_factory=list)
    zero_redesigns_mid_story: bool
    score: int
    notes: str


class WorldConsistencyAudit(BaseModel):
    single_roblox_world: bool
    environment_style_consistent: bool
    lighting_consistent: bool
    atmosphere_consistent: bool
    color_palette_consistent: bool
    camera_quality_consistent: bool
    rendering_quality_consistent: bool
    continuous_movie_feel: bool
    locations: list[str] = Field(default_factory=list)
    environment_details_summary: str
    weather_and_particles: list[str] = Field(default_factory=list)
    wide_shot_usage: str
    texture_detail_level: str
    score: int


class FlowContinuityAudit(BaseModel):
    seamless_transitions: bool
    first_1_to_2s_visually_connect: bool
    no_sudden_location_changes: bool
    no_scene_resets: bool
    strong_final_frames_for_google_flow: bool
    score: int
    notes: str


class HookAndStructureAudit(BaseModel):
    hook_0_to_2s_spoken: str = Field(description="Exact spoken words or text in the first 0-2 seconds.")
    hook_0_to_2s_visual: str = Field(description="Exact visual action shown in the first 0-2 seconds.")
    hook_type: str = Field(description="e.g. Town-Rule, Shock/Mystery, Rich-vs-Poor Conflict, Emotional Dilemma.")
    creates_curiosity_within_2s: bool
    no_slow_introduction: bool
    triggers_what_happened_question: bool
    triggers_what_next_question: bool
    estimated_scene_count: int
    average_scene_duration_sec: float
    matches_9x8s_structure: bool = Field(description="Whether pacing/structure aligns with 9 scenes x 8s.")
    subtitle_style: str = Field(description="Caption font/color/position/1-word vs phrase style, or none.")
    score: int


class VisualStorytellingAndDialogueAudit(BaseModel):
    visual_storytelling_priority_met: bool = Field(
        description="Most important moments happen visually (actions, discoveries, expressions, surprises) rather than long dialogue."
    )
    key_visual_moments: list[str] = Field(default_factory=list)
    language_detected: str = Field(description="ISO code such as 'de', 'en', 'es', or 'none'.")
    dialogue_is_minimal: bool
    only_characters_speak: bool
    simple_american_english: bool
    short_natural_sentences: bool
    has_narrator: bool
    has_voice_over: bool
    strict_15img_dialogue_compliant: bool = Field(
        description="True ONLY if no narrator, no voice-over, only characters speak in short simple American English."
    )
    niche_vs_rubric_note: str = Field(
        description="Explains German #indieserstadt narrator conventions vs strict 15-image no-narrator rule."
    )
    score: int


class RetentionBoostAudit(BaseModel):
    triggers_found: list[str] = Field(
        default_factory=list,
        description="Subset of: Surprise, Mystery, Discovery, Emotional moment, Wealth upgrade, "
        "Secret reveal, Unexpected problem, Unexpected opportunity.",
    )
    every_scene_has_trigger: bool
    every_scene_ends_mini_cliffhanger: bool
    never_feels_complete_early: bool
    final_scene_satisfying_payoff: bool
    payoff_summary: str
    score: int


class YouTubeOptimizationAudit(BaseModel):
    curiosity_gaps: bool
    emotional_moments: bool
    unexpected_twists: bool
    retention_hooks: bool
    visual_contrast: bool
    surprise_events: bool
    rich_vs_poor_contrast: bool
    secret_discoveries: bool
    hidden_opportunities: bool
    mystery_elements: bool
    satisfying_ending: bool
    binge_worthy_score: int
    clickability_reason: str


class MusicAudioAnimationVisuals(BaseModel):
    color_mood_and_palette_summary: str
    lighting_and_bloom_style: str
    music_genre_and_mood_by_act: list[str] = Field(default_factory=list)
    music_shift_timestamps: list[str] = Field(default_factory=list)
    music_energy_arc: str
    sfx_with_timestamps: list[str] = Field(default_factory=list)
    voice_style_and_pacing: str
    animation_style_and_rig: str = Field(description="Roblox R6/R15/custom, face decals, motion smoothness.")
    animation_sync_to_audio: str = Field(description="Whether gestures/walk/expressions match audio beats.")
    camera_style_summary: str = Field(description="Wide overview, close-ups, tracking, zoom-ins, impact shakes.")


class SceneDetail(BaseModel):
    scene_number: int
    start_sec: float
    end_sec: float
    detailed_visual_summary: str
    camera_angle: str
    camera_movement: str
    character_actions: str
    facial_expressions: str
    environment_details: str
    visual_effects: str
    emotional_context: str
    story_continuity: str
    mini_cliffhanger: str
    retention_triggers: list[str] = Field(default_factory=list)
    spoken_lines: str
    music_and_sfx: str


class VideoAnalysisResult(BaseModel):
    full_transcript: str = Field(description="Complete verbatim transcript of spoken narration and/or character dialogue.")
    story_beats: StoryBeats
    content_and_category: ContentSafetyAndCategory
    visual_style_lock: VisualStyleLockAudit
    character_consistency: CharacterConsistencyAudit
    world_consistency: WorldConsistencyAudit
    flow_continuity: FlowContinuityAudit
    hook_and_structure: HookAndStructureAudit
    visual_storytelling_and_dialogue: VisualStorytellingAndDialogueAudit
    retention_boost: RetentionBoostAudit
    youtube_optimization: YouTubeOptimizationAudit
    music_audio_animation: MusicAudioAnimationVisuals
    scenes: list[SceneDetail] = Field(default_factory=list)
    overall_15img_rubric_score: int = Field(
        description="Strict score 0-100 against ALL 15 uploaded guideline images."
    )
    niche_virality_score: int = Field(
        description="Real-world TikTok/Shorts viral strength 0-100 in the #indieserstadt / Roblox story niche "
        "(evaluated fairly even if German narrator is used)."
    )
    top_strengths: list[str] = Field(default_factory=list)
    rubric_violations_and_gaps: list[str] = Field(default_factory=list)
    actionable_improvements: list[str] = Field(default_factory=list)
