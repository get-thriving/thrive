"""Tests for the API for initiatives."""

from collections.abc import Callable, Iterator

import pytest
import requests
from jupiter_webapi_client.api.habits.habit_create import (
    sync_detailed as habit_create_sync,
)
from jupiter_webapi_client.api.initiatives.initiative_create import (
    sync_detailed as initiative_create_sync,
)
from jupiter_webapi_client.api.test_helper.workspace_set_feature import (
    sync_detailed as workspace_set_feature_sync,
)
from jupiter_webapi_client.client import AuthenticatedClient
from jupiter_webapi_client.models.difficulty import Difficulty
from jupiter_webapi_client.models.eisen import Eisen
from jupiter_webapi_client.models.habit import Habit
from jupiter_webapi_client.models.habit_create_args import HabitCreateArgs
from jupiter_webapi_client.models.habit_create_result import HabitCreateResult
from jupiter_webapi_client.models.initiative import Initiative
from jupiter_webapi_client.models.initiative_create_args import InitiativeCreateArgs
from jupiter_webapi_client.models.initiative_create_result import (
    InitiativeCreateResult,
)
from jupiter_webapi_client.models.recurring_task_period import RecurringTaskPeriod
from jupiter_webapi_client.models.workspace_feature import WorkspaceFeature
from jupiter_webapi_client.models.workspace_set_feature_args import (
    WorkspaceSetFeatureArgs,
)

from itests.api.conftest import AnotherUserAndWorkspace
from itests.helpers import get_parsed_from_response

_FEATURES = [WorkspaceFeature.INITIATIVES, WorkspaceFeature.METRICS]


def _set_features(client: AuthenticatedClient, value: bool) -> None:
    for feature in _FEATURES:
        workspace_set_feature_sync(
            client=client, body=WorkspaceSetFeatureArgs(feature=feature, value=value)
        )


@pytest.fixture(autouse=True, scope="module")
def _enable_initiatives_feature(
    logged_in_client: AuthenticatedClient,
) -> Iterator[None]:
    try:
        _set_features(logged_in_client, True)
        yield
    finally:
        _set_features(logged_in_client, False)


@pytest.fixture()
def create_initiative(
    logged_in_client: AuthenticatedClient,
) -> Callable[[str], Initiative]:
    def _create_initiative(name: str) -> Initiative:
        result = initiative_create_sync(
            client=logged_in_client,
            body=InitiativeCreateArgs(
                name=name, is_key=False, start_date="2027-01", end_date="2027-Q4"
            ),
        )
        return get_parsed_from_response(InitiativeCreateResult, result).new_initiative

    return _create_initiative


@pytest.fixture()
def gym(logged_in_client: AuthenticatedClient) -> Habit:
    """A weekly habit."""
    result = habit_create_sync(
        client=logged_in_client,
        body=HabitCreateArgs(
            name="Go to the gym",
            period=RecurringTaskPeriod.WEEKLY,
            is_key=False,
            eisen=Eisen.REGULAR,
            difficulty=Difficulty.MEDIUM,
        ),
    )
    return get_parsed_from_response(HabitCreateResult, result).new_habit


class _Api:
    """Calls to the routes for initiatives, with an API key."""

    def __init__(self, api_url: str, api_key: str) -> None:
        self._base_url = f"{api_url}/v1/initiatives"
        self._headers = {"Authorization": f"Bearer {api_key}"}

    def __call__(
        self,
        method: str,
        path: str = "",
        json: dict[str, object] | None = None,
        params: dict[str, object] | None = None,
    ) -> requests.Response:
        return requests.request(
            method,
            f"{self._base_url}{path}",
            headers=self._headers,
            json=json,
            params=params,  # type: ignore[arg-type]
            timeout=10,
        )

    def add_gym(self, initiative: Initiative, gym: Habit) -> requests.Response:
        """Add the habit to the initiative, to do twenty times."""
        return self(
            "POST",
            f"/{initiative.ref_id}/measures",
            json={
                "initiative_ref_id": initiative.ref_id,
                "subject": f"Habit:std:{gym.ref_id}",
                "target": {
                    "kind": "times",
                    "checkpoints": [{"value": 20, "date": None}],
                },
            },
        )

    def find(self, **params: object) -> list[str]:
        """The names of the initiatives found."""
        response = self("GET", params=params)
        assert response.status_code == 200
        return sorted(it["initiative"]["name"] for it in response.json()["entries"])


@pytest.fixture()
def api(api_url: str, api_key: str) -> _Api:
    """The routes for initiatives."""
    return _Api(api_url, api_key)


def _unchanged(*names: str) -> dict[str, object]:
    return {name: {"should_change": False} for name in names}


def _update_body(**changes: object) -> dict[str, object]:
    fields = [
        "name",
        "status",
        "aspect_ref_id",
        "chapter_ref_id",
        "goal_ref_id",
        "is_key",
        "start_date",
        "end_date",
    ]
    return {
        **_unchanged(*fields),
        **{
            name: {"should_change": True, "value": value}
            for name, value in changes.items()
        },
    }


def test_api_initiative_create(api: _Api) -> None:
    response = api(
        "POST",
        json={
            "name": "Health as a focus",
            "is_key": True,
            "start_date": "2027-01",
            "end_date": "2027-Q4",
        },
    )

    assert response.status_code == 200
    initiative = response.json()["new_initiative"]
    assert initiative["name"] == "Health as a focus"
    assert initiative["status"] == "not-started"
    assert initiative["start_date"] == "2027-01"
    assert initiative["end_date"] == "2027-Q4"
    assert initiative["is_key"] is True


def test_api_initiative_update_and_find_by_status(api: _Api, create_initiative) -> None:
    create_initiative("Not started yet")
    plays = create_initiative("Read the plays")
    health = create_initiative("Health as a focus")

    for initiative, status in ((plays, "finished"), (health, "in-progress")):
        response = api("PUT", f"/{initiative.ref_id}", json=_update_body(status=status))
        assert response.status_code == 200
        assert response.json()["updated_initiative"]["status"] == status

    assert api.find(filter_statuses="in-progress") == ["Health as a focus"]
    assert api.find(filter_statuses=["in-progress", "finished"]) == [
        "Health as a focus",
        "Read the plays",
    ]


def test_api_initiative_measures(api: _Api, create_initiative, gym: Habit) -> None:
    initiative = create_initiative("Health as a focus")

    created = api.add_gym(initiative, gym)
    assert created.status_code == 200
    measure = created.json()["new_measure"]
    assert measure["role"] == "effort"

    updated = api(
        "PUT",
        f"/{initiative.ref_id}/measures/{measure['ref_id']}",
        json={
            "role": {"should_change": True, "value": "outcome"},
            "target": {
                "should_change": True,
                "value": {
                    "kind": "share",
                    "checkpoints": [
                        {"value": 50, "date": "2027-03-01"},
                        {"value": 75, "date": "2027-06-01"},
                        {"value": 90, "date": None},
                    ],
                },
            },
        },
    )
    assert updated.status_code == 200

    loaded = api("GET", f"/{initiative.ref_id}")
    assert loaded.status_code == 200
    (entry,) = loaded.json()["measures"]
    assert entry["measure"]["role"] == "outcome"
    assert len(entry["measure"]["target"]["checkpoints"]) == 3
    assert entry["progress"]["state"]

    for_gym = api("GET", "/for-subject", params={"subject": f"Habit:std:{gym.ref_id}"})
    assert for_gym.status_code == 200
    assert [it["initiative"]["ref_id"] for it in for_gym.json()["entries"]] == [
        initiative.ref_id
    ]

    removed = api("DELETE", f"/{initiative.ref_id}/measures/{measure['ref_id']}/remove")
    assert removed.status_code == 200
    assert api("GET", f"/{initiative.ref_id}").json()["measures"] == []


def test_api_initiative_measure_archive(
    api: _Api, create_initiative, gym: Habit
) -> None:
    initiative = create_initiative("Health as a focus")
    measure = api.add_gym(initiative, gym).json()["new_measure"]

    archived = api("DELETE", f"/{initiative.ref_id}/measures/{measure['ref_id']}")

    assert archived.status_code == 200
    assert api("GET", f"/{initiative.ref_id}").json()["measures"] == []


def test_api_initiative_archive_and_remove(api: _Api, create_initiative) -> None:
    initiative = create_initiative("Learn the cello")

    assert api("DELETE", f"/{initiative.ref_id}").status_code == 200
    assert "Learn the cello" not in api.find()
    assert "Learn the cello" in api.find(allow_archived=True)
    assert (
        api("GET", f"/{initiative.ref_id}", params={"allow_archived": True}).json()[
            "initiative"
        ]["archived"]
        is True
    )

    assert api("DELETE", f"/{initiative.ref_id}/remove").status_code == 200
    assert "Learn the cello" not in api.find(allow_archived=True)


def test_api_initiative_acl(
    api: _Api,
    api_url: str,
    webapi_url: str,
    create_initiative,
    another_user_and_workspace: AnotherUserAndWorkspace,
) -> None:
    initiative = create_initiative("Health as a focus")
    _set_features(
        AuthenticatedClient(
            base_url=webapi_url,
            token=another_user_and_workspace.init_result.auth_token_ext,
        ),
        True,
    )
    other = _Api(api_url, another_user_and_workspace.api_key)
    path = f"/{initiative.ref_id}"

    assert other.find() == []
    for response in (
        other("GET", path),
        other("PUT", path, json=_update_body(name="Hacked")),
        other("DELETE", path),
        other("DELETE", f"{path}/remove"),
    ):
        assert response.status_code == 502
        assert response.json()["status"] == 401
    assert api("GET", path).json()["initiative"]["name"] == "Health as a focus"
