import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import SummaryCard from "@/components/common/SummaryCard";

describe("SummaryCard", () => {
  it("renders a money value with Indian grouping", () => {
    render(<SummaryCard title="Income" value={125000} />);
    expect(screen.getByText(/1,25,000/)).toBeInTheDocument();
  });
});
