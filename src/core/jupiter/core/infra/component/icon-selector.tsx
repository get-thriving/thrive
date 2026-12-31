import { Button, ButtonGroup, OutlinedInput } from "@mui/material";
import type { EmojiClickData } from "emoji-picker-react";
import EmojiPicker, { EmojiStyle } from "emoji-picker-react";
import { useState } from "react";

import { ClientOnly } from "#/core/infra/component/client-only";

interface Props {
  defaultIcon?: string | null;
  readOnly: boolean;
  /** Told of each change, as it is made: "" when cleared. */
  onChange?: (icon: string) => void;
}

export function IconSelector({ defaultIcon, readOnly, onChange }: Props) {
  const [selectedIcon, setSelectedIcon] = useState(defaultIcon);
  const [showIconSelector, setShowIconSelector] = useState(false);

  function handleClear() {
    setSelectedIcon("");
    onChange?.("");
  }

  function handleChoose() {
    setShowIconSelector((i) => !i);
  }

  function handleSelect(emojiData: EmojiClickData) {
    setSelectedIcon(emojiData.emoji);
    setShowIconSelector(false);
    onChange?.(emojiData.emoji);
  }

  return (
    <>
      <OutlinedInput
        id="icon-input"
        label="Icon"
        name="icon"
        readOnly={true}
        value={selectedIcon}
        endAdornment={
          <ButtonGroup>
            <Button disabled={readOnly} onClick={handleClear}>
              Clear
            </Button>
            <Button
              disabled={readOnly}
              variant={showIconSelector ? "contained" : "outlined"}
              onClick={handleChoose}
            >
              Choose
            </Button>
          </ButtonGroup>
        }
      />

      {showIconSelector && (
        <ClientOnly fallback={<span>{defaultIcon}</span>}>
          {() => (
            <EmojiPicker
              width="auto"
              autoFocusSearch={false}
              allowExpandReactions={false}
              emojiStyle={EmojiStyle.NATIVE}
              onEmojiClick={handleSelect}
            />
          )}
        </ClientOnly>
      )}
    </>
  );
}
