import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { SampleEntryView } from "~/components/sample-entry-view";

describe("a sample journal entry", () => {
  it("shows each question with its answer", () => {
    render(
      <SampleEntryView
        column={{
          kind: "entry",
          units: 2,
          title: "Entry",
          name: "Week 47",
          meta: "Weekly",
          answers: [
            { question: "What went well?", answer: "The long run." },
            { question: "What next?", answer: "Rest." },
          ],
        }}
      />,
    );

    expect(screen.getByText("Week 47")).toBeInTheDocument();
    expect(screen.getByText("Weekly")).toBeInTheDocument();
    expect(
      screen.getByText("What went well?").closest(".sample-answer"),
    ).toHaveTextContent("The long run.");
    expect(
      screen.getByText("What next?").closest(".sample-answer"),
    ).toHaveTextContent("Rest.");
  });
});
