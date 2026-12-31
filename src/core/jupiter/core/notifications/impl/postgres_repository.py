"""PostgreSQL implementation of the repositories of nudges."""

from collections.abc import Mapping
from typing import Final, cast

from jupiter.core.notifications.device_notification_settings import (
    DeviceNotificationSettings,
    DeviceNotificationSettingsRepository,
)
from jupiter.core.notifications.notification_kind import NotificationKind
from jupiter.core.notifications.notification_log_entry import (
    NotificationLogEntry,
    NotificationLogEntryRepository,
)
from jupiter.core.notifications.notification_settings import (
    NotificationSettings,
    NotificationSettingsRepository,
)
from jupiter.core.notifications.push_address import PushAddress
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.realm.realm import RealmCodecRegistry, RealmThing
from jupiter.framework.storage.postgres.repository import (
    PostgresRecordRepository,
    PostgresStubEntityRepository,
)
from jupiter.framework.storage.postgres.row import RowType
from jupiter.framework.storage.repository import (
    RecordAlreadyExistsError,
    RecordNotFoundError,
)
from sqlalchemy import (
    Boolean,
    Column,
    ColumnElement,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    and_,
    delete,
    insert,
    select,
    update,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection


class PostgresNotificationSettingsRepository(
    PostgresStubEntityRepository[NotificationSettings], NotificationSettingsRepository
):
    """Postgres implementation of the repository of which nudges users get."""

    async def find_all_for_users(
        self, user_ref_ids: list[EntityId]
    ) -> list[NotificationSettings]:
        """Find the settings of several users, in one go."""
        result = await self._connection.execute(
            select(self._table).where(
                self._table.c.user_ref_id.in_(
                    [ref_id.as_int() for ref_id in user_ref_ids]
                )
            )
        )
        return [self._row_to_entity(row) for row in result]


class PostgresDeviceNotificationSettingsRepository(
    PostgresRecordRepository[DeviceNotificationSettings, EntityId],
    DeviceNotificationSettingsRepository,
):
    """Postgres implementation of the repository of which devices get nudges."""

    _device_table: Final[Table]

    def __init__(
        self,
        realm_codec_registry: RealmCodecRegistry,
        connection: AsyncConnection,
        metadata: MetaData,
    ) -> None:
        """Constructor."""
        super().__init__(realm_codec_registry, connection, metadata)
        self._device_table = Table(
            "device_notification_settings",
            metadata,
            Column("created_time", DateTime(timezone=True), nullable=False),
            Column("last_modified_time", DateTime(timezone=True), nullable=False),
            Column(
                "device_ref_id",
                Integer,
                ForeignKey("device.ref_id"),
                primary_key=True,
            ),
            Column("user_ref_id", Integer, ForeignKey("user.ref_id"), nullable=False),
            Column("is_on", Boolean, nullable=False),
            Column("push_address", String, nullable=True),
            keep_existing=True,
        )

    async def create(
        self, record: DeviceNotificationSettings
    ) -> DeviceNotificationSettings:
        """Create the settings of a device."""
        try:
            await self._connection.execute(
                insert(self._device_table).values(**self._to_row(record))
            )
        except IntegrityError as err:
            raise RecordAlreadyExistsError(
                f"Notification settings for device {record.key} already exist"
            ) from err
        return record

    async def save(
        self, record: DeviceNotificationSettings
    ) -> DeviceNotificationSettings:
        """Save the settings of a device."""
        result = await self._connection.execute(
            update(self._device_table)
            .where(self._device_table.c.device_ref_id == record.key.as_int())
            .values(**self._to_row(record))
        )
        if result.rowcount == 0:
            raise RecordNotFoundError(
                f"Notification settings for device {record.key} do not exist"
            )
        return record

    async def remove(self, key: EntityId) -> None:
        """Remove the settings of a device."""
        result = await self._connection.execute(
            delete(self._device_table).where(
                self._device_table.c.device_ref_id == key.as_int()
            )
        )
        if result.rowcount == 0:
            raise RecordNotFoundError(
                f"Notification settings for device {key} do not exist"
            )

    async def load_by_key_optional(
        self, key: EntityId
    ) -> DeviceNotificationSettings | None:
        """Load the settings of a device, if it has any."""
        found = await self._find(self._device_table.c.device_ref_id == key.as_int())
        return found[0] if found else None

    async def find_all(
        self, prefix: EntityId | list[EntityId]
    ) -> list[DeviceNotificationSettings]:
        """Find the settings of a device, or of several."""
        prefixes = prefix if isinstance(prefix, list) else [prefix]
        return await self._find(
            self._device_table.c.device_ref_id.in_(
                [ref_id.as_int() for ref_id in prefixes]
            )
        )

    async def find_all_for_user(
        self, user_ref_id: EntityId
    ) -> list[DeviceNotificationSettings]:
        """Find those of the devices of a user."""
        return await self._find(
            self._device_table.c.user_ref_id == user_ref_id.as_int()
        )

    async def find_all_to_send_to(self) -> list[DeviceNotificationSettings]:
        """Find those of every device, of any user, that is on and has an address."""
        return await self._find(
            and_(
                self._device_table.c.is_on.is_(True),
                self._device_table.c.push_address.is_not(None),
            )
        )

    async def find_all_at(
        self, push_address: PushAddress
    ) -> list[DeviceNotificationSettings]:
        """Find those of the devices, of any user, with a push address."""
        return await self._find(
            self._device_table.c.push_address
            == self._realm_codec_registry.db_encode(push_address)
        )

    async def _find(
        self, which: ColumnElement[bool]
    ) -> list[DeviceNotificationSettings]:
        result = await self._connection.execute(
            select(self._device_table)
            .where(which)
            .order_by(self._device_table.c.device_ref_id)
        )
        return [self._row_to_entity(row) for row in result]

    def _to_row(self, record: DeviceNotificationSettings) -> Mapping[str, RealmThing]:
        return cast(
            Mapping[str, RealmThing], self._realm_codec_registry.db_encode(record)
        )

    def _row_to_entity(self, row: RowType) -> DeviceNotificationSettings:
        return self._realm_codec_registry.db_decode(
            DeviceNotificationSettings, cast(Mapping[str, RealmThing], row._mapping)
        )


class PostgresNotificationLogEntryRepository(
    PostgresRecordRepository[
        NotificationLogEntry, tuple[EntityId, NotificationKind, ADate]
    ],
    NotificationLogEntryRepository,
):
    """Postgres implementation of the repository of what was decided about nudges."""

    _entry_table: Final[Table]

    def __init__(
        self,
        realm_codec_registry: RealmCodecRegistry,
        connection: AsyncConnection,
        metadata: MetaData,
    ) -> None:
        """Constructor."""
        super().__init__(realm_codec_registry, connection, metadata)
        self._entry_table = Table(
            "notification_log_entry",
            metadata,
            Column("created_time", DateTime(timezone=True), nullable=False),
            Column("last_modified_time", DateTime(timezone=True), nullable=False),
            Column("user_ref_id", Integer, ForeignKey("user.ref_id"), primary_key=True),
            Column("kind", String(32), primary_key=True),
            Column("date", Date, primary_key=True),
            Column("outcome", String(32), nullable=False),
            Column("deliveries", JSONB, nullable=False),
            keep_existing=True,
        )

    async def create(self, record: NotificationLogEntry) -> NotificationLogEntry:
        """Create an entry."""
        try:
            await self._connection.execute(
                insert(self._entry_table).values(**self._to_row(record))
            )
        except IntegrityError as err:
            raise RecordAlreadyExistsError(
                f"Notification log entry {_key_str(record.key)} already exists"
            ) from err
        return record

    async def save(self, record: NotificationLogEntry) -> NotificationLogEntry:
        """Save an entry."""
        result = await self._connection.execute(
            update(self._entry_table)
            .where(self._has_key(record.key))
            .values(**self._to_row(record))
        )
        if result.rowcount == 0:
            raise RecordNotFoundError(
                f"Notification log entry {_key_str(record.key)} does not exist"
            )
        return record

    async def remove(self, key: tuple[EntityId, NotificationKind, ADate]) -> None:
        """Remove an entry."""
        result = await self._connection.execute(
            delete(self._entry_table).where(self._has_key(key))
        )
        if result.rowcount == 0:
            raise RecordNotFoundError(
                f"Notification log entry {_key_str(key)} does not exist"
            )

    async def load_by_key_optional(
        self, key: tuple[EntityId, NotificationKind, ADate]
    ) -> NotificationLogEntry | None:
        """Load an entry, if there is one."""
        result = await self._connection.execute(
            select(self._entry_table).where(self._has_key(key))
        )
        row = result.first()
        return self._row_to_entity(row) if row is not None else None

    async def find_all(
        self, prefix: EntityId | list[EntityId]
    ) -> list[NotificationLogEntry]:
        """Find the entries of a user, or of several, oldest first."""
        prefixes = prefix if isinstance(prefix, list) else [prefix]
        result = await self._connection.execute(
            select(self._entry_table)
            .where(
                self._entry_table.c.user_ref_id.in_(
                    [ref_id.as_int() for ref_id in prefixes]
                )
            )
            .order_by(self._entry_table.c.date, self._entry_table.c.kind)
        )
        return [self._row_to_entity(row) for row in result]

    async def remove_all_before(self, user_ref_id: EntityId, date: ADate) -> int:
        """Remove those of a user from before a day, and give how many there were."""
        result = await self._connection.execute(
            delete(self._entry_table)
            .where(self._entry_table.c.user_ref_id == user_ref_id.as_int())
            .where(
                self._entry_table.c.date < self._realm_codec_registry.db_encode(date)
            )
        )
        return result.rowcount

    def _has_key(
        self, key: tuple[EntityId, NotificationKind, ADate]
    ) -> ColumnElement[bool]:
        user_ref_id, kind, date = key
        return and_(
            self._entry_table.c.user_ref_id == user_ref_id.as_int(),
            self._entry_table.c.kind == kind.value,
            self._entry_table.c.date == self._realm_codec_registry.db_encode(date),
        )

    def _to_row(self, record: NotificationLogEntry) -> Mapping[str, RealmThing]:
        return cast(
            Mapping[str, RealmThing], self._realm_codec_registry.db_encode(record)
        )

    def _row_to_entity(self, row: RowType) -> NotificationLogEntry:
        return self._realm_codec_registry.db_decode(
            NotificationLogEntry, cast(Mapping[str, RealmThing], row._mapping)
        )


def _key_str(key: tuple[EntityId, NotificationKind, ADate]) -> str:
    return ":".join(str(part) for part in key)
