"""0.43.0: fejl fundet, da al kode blev læst igennem linje for linje."""

from __future__ import annotations

from unittest.mock import patch

from custom_components.menumate import manager as manager_module
from custom_components.menumate.const import CONF_AVOID

from .test_config_flow import open_options
from .test_v0420 import _frontend, _serialize


async def test_a_cleared_field_stays_empty_when_another_is_wrong(hass, setup) -> None:
    setup.runtime_data._set_options(**{CONF_AVOID: "koriander"})
    await hass.async_block_till_done()
    result = await open_options(hass, setup)
    data = _frontend(_serialize(result["data_schema"]))
    assert data["food"].pop(CONF_AVOID)
    data["menu"]["skip_dates"] = "juleaften"
    result = await hass.config_entries.options.async_configure(result["flow_id"], data)
    assert result["errors"] == {"base": "bad_dates"}
    assert not _frontend(_serialize(result["data_schema"]))["food"].get(CONF_AVOID)


async def test_a_new_store_in_the_name_moves_the_item(hass, setup) -> None:
    manager = setup.runtime_data
    names = ["Netto", "REMA 1000"]
    manager.add_manual("smør", names[0])
    key = next(iter(manager.manual_stores))
    with patch.object(manager, "store_names", return_value=names):
        await manager.async_rename_own(key, f"smør ({names[1]})", False)
    assert list(manager.manual_stores.values()) == [names[1]]


async def test_what_was_learned_is_only_worked_out_when_something_changed(hass, setup) -> None:
    manager = setup.runtime_data
    with patch.object(manager_module, "learned_dislikes", return_value=[]) as work:
        manager._learned = None
        manager.learned(), manager.learned()
        assert work.call_count == 1
        manager.history.record_served("Ny ret", manager_module.dt_util.now().date())
        manager.learned()
        assert work.call_count == 2
