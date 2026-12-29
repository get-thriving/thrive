/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ImageUrl } from './ImageUrl';
import type { User } from './User';
import type { UserScoreHistory } from './UserScoreHistory';
import type { UserScoreOverview } from './UserScoreOverview';
import type { UserStreakHistory } from './UserStreakHistory';
import type { UserStreakOverview } from './UserStreakOverview';
/**
 * User find result.
 */
export type UserLoadResult = {
    user: User;
    user_avatar_url: ImageUrl;
    user_score_overview?: (UserScoreOverview | null);
    user_score_history?: (UserScoreHistory | null);
    user_streak_overview?: (UserStreakOverview | null);
    user_streak_history?: (UserStreakHistory | null);
};

