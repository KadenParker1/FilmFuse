package com.pm.filmfuse.reco.model;

/** How an eligible candidate pool is ordered before it is cut to its limit. */
public enum PoolOrder {

    /** TMDB popularity first: what is trending now (group sessions, "For you"). */
    POPULAR("m.popularity desc nulls last, m.id"),

    /**
     * Vote count first: movies most people have seen (the calibration deck asks users to rate what
     * they know, so a 2026 release nobody has watched yet is a wasted card).
     */
    WELL_KNOWN("m.vote_count desc nulls last, m.popularity desc nulls last, m.id");

    private final String orderBy;

    PoolOrder(String orderBy) {
        this.orderBy = orderBy;
    }

    /** The SQL {@code order by} terms (fixed constants, never user input). */
    public String orderBy() {
        return orderBy;
    }
}
