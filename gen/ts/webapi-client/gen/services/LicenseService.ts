/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { IssueManualLicenseArgs } from '../models/IssueManualLicenseArgs';
import type { IssueManualLicenseResult } from '../models/IssueManualLicenseResult';
import type { UploadLicenseArgs } from '../models/UploadLicenseArgs';
import type { UploadLicenseResult } from '../models/UploadLicenseResult';
import type { CancelablePromise } from '../core/CancelablePromise';
import type { BaseHttpRequest } from '../core/BaseHttpRequest';
export class LicenseService {
    constructor(public readonly httpRequest: BaseHttpRequest) {}
    /**
     * Make a license file by hand, in the CLI, for testing.
     *
     * It signs a self-hosted license with the key this deployment is configured to
     * sign with, which on a developer's machine is the one `mise run install` made.
     * It stores nothing: the file is for somebody to upload, as a buyer would. A
     * deployment with no signing key has nothing to sign with, and says so.
     *
     * @param requestBody The input data
     * @returns IssueManualLicenseResult Successful response
     * @throws ApiError
     */
    public issueManualLicense(
        requestBody?: IssueManualLicenseArgs,
    ): CancelablePromise<IssueManualLicenseResult> {
        return this.httpRequest.request({
            method: 'POST',
            url: '/issue-manual-license',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                400: `Error response for EntityAlreadyExistsError, InvalidOAuthRequestError, InvalidOAuthGrantError`,
                401: `Error response for ExpiredAuthTokenError, UserNotAllowedAccessToEntityError`,
                404: `Error response for EntityNotFoundError`,
                406: `Error response for UnavailableGloballyError, UnavailableForComponentError, UnavailableForContextError`,
                409: `Error response for UserAlreadyExistsButIsArchivedError, TimePlanExistsForDatePeriodCombinationError, BigPlanMilestoneAlreadyExistsForDateError, JournalExistsForDatePeriodCombinationError, ContactAlreadyExistsError, TagAlreadyExistsError, EntityIsAlreadyActiveError, EntityIsAlreadyDraftError`,
                410: `Error response for UserNotFoundError, WorkspaceNotFoundError`,
                422: `Error response for JSONDecodeError, InputValidationError, MultiInputValidationError, RealmDecodingError, UserAlreadyExistsError, WorkspaceAlreadyExistsError, InvalidLoginCredentialsError, InvalidLoginMethodError, AuthLinkError, InvalidAPIKeyError, AspectInSignificantUseError, UserEmailAlreadyVerifiedError, ContactInSignificantUseError, InvalidEmailAttemptVerificationStateError, EmailAttemptVerificationExpiredError, NoActiveEmailVerificationAttemptError`,
                426: `Error response for InvalidAuthTokenError`,
                429: `Error response for TooManyEmailVerificationAttemptsError`,
                502: `Error response for EmailSendError`,
            },
        });
    }
    /**
     * Install a license file on this instance, for an admin.
     *
     * The file is checked against the keys this install trusts. A license that is
     * for hosted, that was uploaded before, or that has already run out is refused,
     * and the message says which. It sits under the license domain of the admin who
     * uploads it, and applies to the whole instance.
     *
     * It replaces the licenses it covers: those that end no later than it does,
     * when it has already started. A renewal that starts later waits, and an older
     * file with a longer run left never takes anything away.
     *
     * @param requestBody The input data
     * @returns UploadLicenseResult Successful response
     * @throws ApiError
     */
    public uploadLicense(
        requestBody?: UploadLicenseArgs,
    ): CancelablePromise<UploadLicenseResult> {
        return this.httpRequest.request({
            method: 'POST',
            url: '/upload-license',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                400: `Error response for EntityAlreadyExistsError, InvalidOAuthRequestError, InvalidOAuthGrantError`,
                401: `Error response for ExpiredAuthTokenError, UserNotAllowedAccessToEntityError`,
                404: `Error response for EntityNotFoundError`,
                406: `Error response for UnavailableGloballyError, UnavailableForComponentError, UnavailableForContextError`,
                409: `Error response for UserAlreadyExistsButIsArchivedError, TimePlanExistsForDatePeriodCombinationError, BigPlanMilestoneAlreadyExistsForDateError, JournalExistsForDatePeriodCombinationError, ContactAlreadyExistsError, TagAlreadyExistsError, EntityIsAlreadyActiveError, EntityIsAlreadyDraftError`,
                410: `Error response for UserNotFoundError, WorkspaceNotFoundError`,
                422: `Error response for JSONDecodeError, InputValidationError, MultiInputValidationError, RealmDecodingError, UserAlreadyExistsError, WorkspaceAlreadyExistsError, InvalidLoginCredentialsError, InvalidLoginMethodError, AuthLinkError, InvalidAPIKeyError, AspectInSignificantUseError, UserEmailAlreadyVerifiedError, ContactInSignificantUseError, InvalidEmailAttemptVerificationStateError, EmailAttemptVerificationExpiredError, NoActiveEmailVerificationAttemptError`,
                426: `Error response for InvalidAuthTokenError`,
                429: `Error response for TooManyEmailVerificationAttemptsError`,
                502: `Error response for EmailSendError`,
            },
        });
    }
}
