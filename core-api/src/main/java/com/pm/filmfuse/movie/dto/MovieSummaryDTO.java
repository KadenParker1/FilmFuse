package com.pm.filmfuse.movie.dto;

import java.util.List;

/**
 * A movie in a list (search, popular, recommendations, sessions, the rating deck). {@code id} is the
 * TMDB id; {@code posterUrl} is absolute or null. {@code overview}: TMDB's plot summary, null when it
 * has none - cards show it so people know what a pick is about. Mirrored by hand in
 * client/types/api.ts - keep them in sync.
 */
public record MovieSummaryDTO(
        int id,
        String title,
        Integer releaseYear,
        String posterUrl,
        List<Integer> genreIds,
        Double voteAverage,
        String overview) {
}
