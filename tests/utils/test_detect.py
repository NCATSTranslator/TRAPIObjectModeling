"""Tests for translator_tom.detect (transmission-level TRAPI version detection)."""

import pytest

import translator_tom.detect.types as detect_types
from translator_tom import VersionDetector, detect_version

V1_6 = "1.6.x"
V2_0 = "2.0.x"


def expect(highest_exact, highest_compatible, versions):
    """Build an expected DetectionResult dict."""
    return {
        "highest_exact": highest_exact,
        "highest_compatible": highest_compatible,
        "versions": versions,
    }


class TestSchemaVersion:
    def test_exact_2_0(self):
        data = {"schema_version": "2.0.0", "message": {}}
        assert detect_version(data, "Response") == expect(V2_0, None, {V2_0: "exact"})

    def test_exact_1_6(self):
        data = {"schema_version": "1.6.0", "message": {}}
        assert detect_version(data, "Response") == expect(V1_6, None, {V1_6: "exact"})

    def test_patch_normalizes_to_family(self):
        data = {"schema_version": "1.6.3", "message": {}}
        assert detect_version(data, "Response") == expect(V1_6, None, {V1_6: "exact"})

    def test_two_part_version(self):
        data = {"schema_version": "2.0", "message": {}}
        assert detect_version(data, "Response") == expect(V2_0, None, {V2_0: "exact"})

    def test_beats_contradicting_structure(self):
        # declared 2.0 wins over a 1.6-shaped list binding
        data = {
            "schema_version": "2.0.0",
            "message": {"results": [{"node_bindings": {"n0": [{"id": "X"}]}}]},
        }
        assert detect_version(data, "Response") == expect(V2_0, None, {V2_0: "exact"})

    def test_unparseable_falls_through_to_structure(self):
        data = {"schema_version": "latest", "parameters": {}}
        assert detect_version(data, "Query") == expect(V2_0, None, {V2_0: "exact"})

    def test_non_string_falls_through(self):
        data = {"schema_version": None, "log_level": "DEBUG"}
        assert detect_version(data, "Query") == expect(V1_6, None, {V1_6: "exact"})

    def test_unsupported_raises(self):
        with pytest.raises(ValueError, match="Unsupported TRAPI schema_version"):
            detect_version({"schema_version": "3.0.0", "message": {}}, "Response")


class TestParameterPlacement:
    def test_parameters_is_2_0(self):
        data = {"parameters": {}, "message": {}}
        assert detect_version(data, "Query") == expect(
            V2_0, V1_6, {V2_0: "exact", V1_6: "compatible"}
        )

    def test_log_level_is_1_6(self):
        data = {"log_level": "DEBUG", "message": {}}
        assert detect_version(data, "Query") == expect(
            V1_6, V2_0, {V2_0: "compatible", V1_6: "exact"}
        )

    def test_bypass_cache_is_1_6(self):
        data = {"bypass_cache": True, "message": {}}
        assert detect_version(data, "Query") == expect(
            V1_6, V2_0, {V2_0: "compatible", V1_6: "exact"}
        )

    def test_parameters_on_response_is_not_2_0_exact(self):
        # a top-level `parameters` block is a Query marker, meaningless on a Response:
        # the 1.6 edge (no KL/AT) pins 1.6, and 2.0 rejects it (KL/AT are required)
        edges = {"e0": {"subject": "a", "object": "b", "predicate": "p"}}
        data = {"parameters": {}, "message": {"knowledge_graph": {"edges": edges}}}
        assert detect_version(data, "Response") == expect(V1_6, None, {V1_6: "exact"})


class TestKnowledgeGraphEdges:
    def test_knowledge_level_is_2_0(self):
        # KL/AT edges are 2.0-only; 1.6 (extra=forbid on Edge) rejects the keys
        edges = {"e0": {"subject": "a", "object": "b", "knowledge_level": "x"}}
        data = {"message": {"knowledge_graph": {"edges": edges}}}
        assert detect_version(data, "Response") == expect(V2_0, None, {V2_0: "exact"})

    def test_agent_type_is_2_0(self):
        edges = {"e0": {"subject": "a", "object": "b", "agent_type": "x"}}
        data = {"message": {"knowledge_graph": {"edges": edges}}}
        assert detect_version(data, "Response") == expect(V2_0, None, {V2_0: "exact"})

    def test_edge_without_kl_at_is_1_6(self):
        # a KL/AT-less edge pins 1.6; 2.0 requires knowledge_level/agent_type
        edges = {"e0": {"subject": "a", "object": "b", "predicate": "p"}}
        data = {"message": {"knowledge_graph": {"edges": edges}}}
        assert detect_version(data, "Response") == expect(V1_6, None, {V1_6: "exact"})


class TestResultBindings:
    def test_ids_object_is_2_0(self):
        # an object binding pins 2.0; a 1.6 binding map holds lists, not objects
        data = {"message": {"results": [{"node_bindings": {"n0": {"ids": ["X"]}}}]}}
        assert detect_version(data, "Response") == expect(V2_0, None, {V2_0: "exact"})

    def test_list_binding_is_1_6(self):
        # a list binding pins 1.6; a 2.0 binding map holds single objects
        data = {"message": {"results": [{"node_bindings": {"n0": [{"id": "X"}]}}]}}
        assert detect_version(data, "Response") == expect(V1_6, None, {V1_6: "exact"})

    def test_list_edge_binding_in_analysis_is_1_6(self):
        # edge_bindings on an analysis follow the same list(1.6) vs object(2.0) split
        analysis = {"edge_bindings": {"e0": [{"id": "x"}]}}
        data = {"message": {"results": [{"analyses": [analysis]}]}}
        assert detect_version(data, "Response") == expect(V1_6, None, {V1_6: "exact"})

    def test_object_path_binding_in_analysis_is_2_0(self):
        # path_bindings likewise: a single object is 2.0's shape
        analysis = {"path_bindings": {"p0": {"id": "x"}}}
        data = {"message": {"results": [{"analyses": [analysis]}]}}
        assert detect_version(data, "Response") == expect(V2_0, None, {V2_0: "exact"})


class TestQueryGraphEdges:
    def test_qualifier_constraints_is_1_6(self):
        edges = {"e0": {"subject": "n0", "object": "n1", "qualifier_constraints": []}}
        data = {"message": {"query_graph": {"edges": edges}}}
        assert detect_version(data, "Query") == expect(
            V1_6, V2_0, {V2_0: "compatible", V1_6: "exact"}
        )

    def test_attribute_constraints_is_1_6(self):
        edges = {"e0": {"subject": "n0", "object": "n1", "attribute_constraints": []}}
        data = {"message": {"query_graph": {"edges": edges}}}
        assert detect_version(data, "Query") == expect(
            V1_6, V2_0, {V2_0: "compatible", V1_6: "exact"}
        )

    def test_constraints_object_is_2_0(self):
        edges = {
            "e0": {"subject": "n0", "object": "n1", "constraints": {"qualifiers": []}}
        }
        data = {"message": {"query_graph": {"edges": edges}}}
        assert detect_version(data, "Query") == expect(
            V2_0, V1_6, {V2_0: "exact", V1_6: "compatible"}
        )


class TestQueryTopLevelFallback:
    def test_parameters_falls_through_to_query_graph(self):
        # a query_graph marker is more specific than top-level `parameters`:
        # stray `parameters` on a 1.6-shaped query_graph does not override it
        edges = {"e0": {"subject": "n0", "object": "n1", "qualifier_constraints": []}}
        data = {"parameters": {}, "message": {"query_graph": {"edges": edges}}}
        assert detect_version(data, "Query") == expect(
            V1_6, V2_0, {V2_0: "compatible", V1_6: "exact"}
        )

    def test_log_level_falls_through_to_query_graph(self):
        # likewise a stray 1.6 flag does not override a 2.0-shaped query_graph
        edges = {
            "e0": {"subject": "n0", "object": "n1", "constraints": {"qualifiers": []}}
        }
        data = {"log_level": "DEBUG", "message": {"query_graph": {"edges": edges}}}
        assert detect_version(data, "Query") == expect(
            V2_0, V1_6, {V2_0: "exact", V1_6: "compatible"}
        )

    def test_parameters_pins_when_query_graph_unspecific(self):
        # no constraint structure to go on -> `parameters` is the 2.0 fallback
        edges = {"e0": {"subject": "n0", "object": "n1"}}
        data = {"parameters": {}, "message": {"query_graph": {"edges": edges}}}
        assert detect_version(data, "Query") == expect(
            V2_0, V1_6, {V2_0: "exact", V1_6: "compatible"}
        )


class TestMetaKnowledgeGraph:
    def test_knowledge_levels_is_2_0(self):
        data = {
            "edges": [
                {
                    "subject": "a",
                    "predicate": "p",
                    "object": "b",
                    "knowledge_levels": ["x"],
                }
            ]
        }
        assert detect_version(data, "MetaKnowledgeGraph") == expect(
            V2_0, None, {V2_0: "exact"}
        )

    def test_sources_is_2_0(self):
        data = {
            "edges": [{"subject": "a", "predicate": "p", "object": "b", "sources": []}]
        }
        assert detect_version(data, "MetaKnowledgeGraph") == expect(
            V2_0, None, {V2_0: "exact"}
        )

    def test_bare_meta_graph_is_compatible(self):
        data = {
            "nodes": {},
            "edges": [{"subject": "a", "predicate": "p", "object": "b"}],
        }
        assert detect_version(data, "MetaKnowledgeGraph") == expect(
            None, V2_0, {V2_0: "compatible", V1_6: "compatible"}
        )

    def test_shapeless_meta_is_unknown(self):
        # lacks the nodes+edges shape of any MetaKnowledgeGraph
        assert detect_version({"edges": []}, "MetaKnowledgeGraph") == expect(
            None, None, {V2_0: "unknown", V1_6: "unknown"}
        )


class TestFallback:
    def test_undetectable_is_compatible(self):
        # AsyncQueryResponse is version-identical -> both compatible
        data = {"job_id": "abc", "status": "Accepted"}
        assert detect_version(data, "AsyncQueryResponse") == expect(
            None, V2_0, {V2_0: "compatible", V1_6: "compatible"}
        )

    def test_empty_message_is_compatible(self):
        # an empty Message is structurally valid for every version
        assert detect_version({"message": {}}, "Response") == expect(
            None, V2_0, {V2_0: "compatible", V1_6: "compatible"}
        )

    def test_shapeless_dict_is_unknown(self):
        # no message -> no version can vouch for it as a Response
        assert detect_version({}, "Response") == expect(
            None, None, {V2_0: "unknown", V1_6: "unknown"}
        )

    def test_result_shape(self):
        result = detect_version({"message": {}}, "Response")
        assert set(result) == {"highest_exact", "highest_compatible", "versions"}
        assert result["highest_compatible"] == V2_0
        assert result["versions"][V2_0] == "compatible"


class TestExtensibility:
    def test_subclass_registers_and_detects(self):
        class _V9_9Detector(VersionDetector):
            major_minor = (9, 9)

            def match_query(self, data):
                return detect_types.NO_MATCH

            match_async_query = match_query
            match_response = match_query
            match_async_query_response = match_query
            match_async_query_status_response = match_query

            def match_meta_knowledge_graph(self, data):
                edges = data.get("edges", [])
                if any("flux_capacitor" in edge for edge in edges):
                    return (True, "exact")
                return detect_types.NO_MATCH

        try:
            assert any(d.major_minor == (9, 9) for d in detect_types._DETECTORS)
            data = {"edges": [{"subject": "a", "flux_capacitor": True}]}
            assert detect_version(data, "MetaKnowledgeGraph") == expect(
                "9.9.x", None, {"9.9.x": "exact"}
            )
            # schema_version routing picks up the new version too
            assert detect_version({"schema_version": "9.9.1"}, "Response") == expect(
                "9.9.x", None, {"9.9.x": "exact"}
            )
        finally:
            detect_types._DETECTORS[:] = [
                d for d in detect_types._DETECTORS if d.major_minor != (9, 9)
            ]

    def test_duplicate_major_minor_rejected(self):
        with pytest.raises(ValueError, match="already registered"):

            class _DupDetector(VersionDetector):
                major_minor = (2, 0)

    def test_missing_major_minor_rejected(self):
        with pytest.raises(TypeError, match="must set `major_minor`"):

            class _NoVersionDetector(VersionDetector):
                pass
