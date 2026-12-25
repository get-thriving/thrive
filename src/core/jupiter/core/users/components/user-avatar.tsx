import { Avatar } from "@mui/material";

import { avatarColorOf } from "#/core/users/avatar-color";
import { initialsOf } from "#/core/users/initials";

interface UserAvatarProps {
  id?: string;
  name: string;
  avatarUrl: string | undefined;
  size: string | number;
}

/**
 * The picture of a user, or their initials when they have none.
 *
 * Not everyone has a picture: Apple gives none to those who sign up with it,
 * and anyone may remove theirs. They get their initials, on a colour of their
 * own, rather than the same faceless figure as everybody else.
 */
export function UserAvatar(props: UserAvatarProps) {
  if (props.avatarUrl !== undefined) {
    return (
      <Avatar
        id={props.id}
        alt={props.name}
        src={props.avatarUrl}
        sx={{ width: props.size, height: props.size }}
      />
    );
  }

  return (
    <Avatar
      id={props.id}
      aria-label={props.name}
      sx={{
        width: props.size,
        height: props.size,
        bgcolor: avatarColorOf(props.name),
        color: "#fff",
        fontSize: `calc(${typeof props.size === "number" ? `${props.size}px` : props.size} * 0.42)`,
      }}
    >
      {initialsOf(props.name)}
    </Avatar>
  );
}
