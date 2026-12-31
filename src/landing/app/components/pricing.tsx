import { landingLinks } from "~/landing-links";
import { formatPrice, PLANS, TRIAL_DAYS } from "~/plans";

/**
 * What Thrive costs. Every plan does everything: what differs is who runs it
 * and how often it is paid for (ADR 0024).
 */
export function Pricing() {
  return (
    <section id="pricing" className="wrap pricing">
      <div className="section-head">
        <h2>Simple pricing.</h2>
        <p className="lead">
          Every plan does everything Thrive does. Try it free for {TRIAL_DAYS}{" "}
          days, with no card needed. Then pick a subscription, or keep your data
          as it is.
        </p>
      </div>
      <div className="pricing-grid">
        {PLANS.map((plan) => (
          <div key={plan.id} id={`plan-${plan.id}`} className="panel plan">
            <p
              className={`label ${plan.kind === "Cloud" ? "label-accent" : "label-teal"}`}
            >
              {plan.kind}
            </p>
            <h3>{plan.name}</h3>
            <p className="plan-price">
              <span className="plan-amount">{formatPrice(plan.price)}</span>
              <span className="plan-per">/ {plan.per}</span>
            </p>
            <ul className="plan-details">
              {plan.details.map((detail) => (
                <li key={detail}>{detail}</li>
              ))}
            </ul>
            <div className="button-row panel-actions">
              {plan.kind === "Cloud" ? (
                <a href={landingLinks.signIn} className="button button-primary">
                  Start free trial
                </a>
              ) : (
                <a
                  href={landingLinks.buySelfHostedLicense}
                  className="button button-primary"
                >
                  Buy a license
                </a>
              )}
            </div>
          </div>
        ))}
      </div>
      <p className="pricing-notes">
        Prices are in US dollars and do not include tax, which is added at
        checkout. Subscriptions renew until you cancel. When a trial or a
        subscription ends, nothing is deleted: the account becomes read-only,
        and you can still see, export and remove everything. See the{" "}
        <a href="/terms-conditions">terms</a> for the details.
      </p>
    </section>
  );
}
