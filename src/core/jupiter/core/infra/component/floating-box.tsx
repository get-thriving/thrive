import { Box, styled } from "@mui/material";

/**
 * Where a card goes that floats over the bottom of the page, in the middle. It
 * is over the columns, and under a dialog.
 */
export const FloatingBox = styled(Box)(({ theme }) => ({
  position: "fixed",
  bottom: 0,
  left: "calc(50% - 150px)",
  width: "300px",
  marginBottom: "1rem",
  padding: "1rem",
  borderRadius: "1rem",
  zIndex: theme.zIndex.modal - 1,
  // The license banner and the messages take the whole bottom of a phone.
  [theme.breakpoints.down("sm")]: {
    marginBottom: "6rem",
  },
}));
