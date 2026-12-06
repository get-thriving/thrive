/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { CreateCheckoutSessionArgs } from '../models/CreateCheckoutSessionArgs';
import type { CreateCheckoutSessionResult } from '../models/CreateCheckoutSessionResult';
import type { CreateInvoicePageArgs } from '../models/CreateInvoicePageArgs';
import type { CreateInvoicePageResult } from '../models/CreateInvoicePageResult';
import type { CreatePortalSessionArgs } from '../models/CreatePortalSessionArgs';
import type { CreatePortalSessionResult } from '../models/CreatePortalSessionResult';
import type { InvoiceLoadArgs } from '../models/InvoiceLoadArgs';
import type { InvoiceLoadResult } from '../models/InvoiceLoadResult';
import type { LoadBillingArgs } from '../models/LoadBillingArgs';
import type { LoadBillingResult } from '../models/LoadBillingResult';
import type { ReceiveStripeWebhookArgs } from '../models/ReceiveStripeWebhookArgs';
import type { ReceiveStripeWebhookResult } from '../models/ReceiveStripeWebhookResult';
import type { SubscriptionLoadArgs } from '../models/SubscriptionLoadArgs';
import type { SubscriptionLoadResult } from '../models/SubscriptionLoadResult';
import type { CancelablePromise } from '../core/CancelablePromise';
import type { BaseHttpRequest } from '../core/BaseHttpRequest';
export class CommerceService {
    constructor(public readonly httpRequest: BaseHttpRequest) {}
    /**
     * Start a Checkout for a hosted subscription, for the user who asks.
     *
     * It is open to a user whose account is read-only, since paying is how they
     * get out of it. The user becomes a customer the first time, which is what ties
     * what they pay to them. A user who already has a subscription that is not
     * over is sent to the customer portal instead, where they can change plan or
     * cancel, so nobody pays twice for the same thing.
     *
     * To hold to that, Stripe is asked, not the mirror, which only learns of a
     * payment when its webhook arrives. The Checkouts the user left open are ended
     * first, so that none of them can be paid after Stripe was asked, and the new
     * one is made so that requests arriving together don't make two.
     *
     * @param requestBody The input data
     * @returns CreateCheckoutSessionResult Successful response
     * @throws ApiError
     */
    public createCheckoutSession(
        requestBody?: CreateCheckoutSessionArgs,
    ): CancelablePromise<CreateCheckoutSessionResult> {
        return this.httpRequest.request({
            method: 'POST',
            url: '/create-checkout-session',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                400: `Error response for EntityAlreadyExistsError, InvalidOAuthRequestError, InvalidOAuthGrantError`,
                401: `Error response for ExpiredAuthTokenError, UserNotAllowedAccessToEntityError`,
                402: `Error response for LicenseRequiredError`,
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
     * Open the customer portal for the user who asks.
     *
     * There is nothing to manage for someone who never bought anything, so it
     * refuses them. It is open to a user whose account is read-only, since the
     * portal is where they fix a payment that failed.
     *
     * @param requestBody The input data
     * @returns CreatePortalSessionResult Successful response
     * @throws ApiError
     */
    public createPortalSession(
        requestBody?: CreatePortalSessionArgs,
    ): CancelablePromise<CreatePortalSessionResult> {
        return this.httpRequest.request({
            method: 'POST',
            url: '/create-portal-session',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                400: `Error response for EntityAlreadyExistsError, InvalidOAuthRequestError, InvalidOAuthGrantError`,
                401: `Error response for ExpiredAuthTokenError, UserNotAllowedAccessToEntityError`,
                402: `Error response for LicenseRequiredError`,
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
     * Load what the user has bought, from the mirror of Stripe that commerce keeps.
     *
     * It never calls Stripe, so it is as fast as any page, and it is open to a user
     * whose account is read-only, who is who needs to see why.
     *
     * @param requestBody The input data
     * @returns LoadBillingResult Successful response
     * @throws ApiError
     */
    public loadBilling(
        requestBody?: LoadBillingArgs,
    ): CancelablePromise<LoadBillingResult> {
        return this.httpRequest.request({
            method: 'POST',
            url: '/load-billing',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                400: `Error response for EntityAlreadyExistsError, InvalidOAuthRequestError, InvalidOAuthGrantError`,
                401: `Error response for ExpiredAuthTokenError, UserNotAllowedAccessToEntityError`,
                402: `Error response for LicenseRequiredError`,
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
     * Get the address of Stripe's page for an invoice of the user who asks.
     *
     * The page shows the invoice, with its receipt and PDF, to whoever has the
     * address, without signing in. Stripe lets the address expire, so it is asked
     * for each time and never kept. It is open to a user whose account is
     * read-only, as the rest of billing is.
     *
     * @param requestBody The input data
     * @returns CreateInvoicePageResult Successful response
     * @throws ApiError
     */
    public createInvoicePage(
        requestBody?: CreateInvoicePageArgs,
    ): CancelablePromise<CreateInvoicePageResult> {
        return this.httpRequest.request({
            method: 'POST',
            url: '/create-invoice-page',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                400: `Error response for EntityAlreadyExistsError, InvalidOAuthRequestError, InvalidOAuthGrantError`,
                401: `Error response for ExpiredAuthTokenError, UserNotAllowedAccessToEntityError`,
                402: `Error response for LicenseRequiredError`,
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
     * Load one invoice of the user: the period it paid for, and its subscription.
     * @param requestBody The input data
     * @returns InvoiceLoadResult Successful response
     * @throws ApiError
     */
    public invoiceLoad(
        requestBody?: InvoiceLoadArgs,
    ): CancelablePromise<InvoiceLoadResult> {
        return this.httpRequest.request({
            method: 'POST',
            url: '/invoice-load',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                400: `Error response for EntityAlreadyExistsError, InvalidOAuthRequestError, InvalidOAuthGrantError`,
                401: `Error response for ExpiredAuthTokenError, UserNotAllowedAccessToEntityError`,
                402: `Error response for LicenseRequiredError`,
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
     * Receive a delivery of Stripe's webhook, and act on the event in it, once.
     *
     * The webhooks service takes the delivery from Stripe and hands it over as it
     * came, body and signature. There is no user: the signature is the
     * authentication, and it is checked here, before anything is read from the body,
     * so that this is safe to leave open to anyone who can reach the WebAPI. A
     * delivery that isn't Stripe's is refused as invalid input.
     *
     * An event only says that something changed, so the work is always to read the
     * subscription it names from Stripe, mirror it, and reconcile it, which issues
     * the licenses its payments are due. A refund is the exception: it revokes the
     * license that was issued for the invoice it paid. An event that was already
     * handled does nothing, as Stripe delivers some more than once. It is marked
     * handled only after all that was done, so that when anything fails the
     * delivery fails too, and Stripe sends it again.
     *
     * @param requestBody The input data
     * @returns ReceiveStripeWebhookResult Successful response
     * @throws ApiError
     */
    public receiveStripeWebhook(
        requestBody?: ReceiveStripeWebhookArgs,
    ): CancelablePromise<ReceiveStripeWebhookResult> {
        return this.httpRequest.request({
            method: 'POST',
            url: '/receive-stripe-webhook',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                400: `Error response for EntityAlreadyExistsError, InvalidOAuthRequestError, InvalidOAuthGrantError`,
                401: `Error response for ExpiredAuthTokenError, UserNotAllowedAccessToEntityError`,
                402: `Error response for LicenseRequiredError`,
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
     * Load one subscription of the user, and what it paid for.
     * @param requestBody The input data
     * @returns SubscriptionLoadResult Successful response
     * @throws ApiError
     */
    public subscriptionLoad(
        requestBody?: SubscriptionLoadArgs,
    ): CancelablePromise<SubscriptionLoadResult> {
        return this.httpRequest.request({
            method: 'POST',
            url: '/subscription-load',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                400: `Error response for EntityAlreadyExistsError, InvalidOAuthRequestError, InvalidOAuthGrantError`,
                401: `Error response for ExpiredAuthTokenError, UserNotAllowedAccessToEntityError`,
                402: `Error response for LicenseRequiredError`,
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
