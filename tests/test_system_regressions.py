"""Regression tests covering DefenseNet guards, validation math, MIL-STD status,
maritime coastal station initialization, and multi-domain platform classification.
"""

import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_defensenet_imports_and_non_torch_workflow():
    """DefenseNet package must import cleanly even when optional [ai] torch is omitted."""
    import defensenet_integration as di
    from defensenet_integration.threat_classifier import (
        classify_threat_signature,
        InterventionRecommendationEngine,
        ThreatClassificationResult,
        ThreatType,
    )

    assert hasattr(di, "TORCH_AVAILABLE")
    assert di.ThreatClassifier is di.ThreatNetworkClassifier

    metrics = {"num_nodes": 5, "density": 0.6, "master_node_id": 0, "cyber_ratio": 0.0}
    ttype, conf, sig = classify_threat_signature(metrics)
    assert ttype == ThreatType.HIERARCHICAL_COMMAND
    assert conf > 0.7
    assert sig is not None

    plan = InterventionRecommendationEngine().generate_plan(
        classification=ThreatClassificationResult(
            threat_type=ttype,
            confidence=conf,
            severity=sig.severity,
            network_metrics=metrics,
            role_assignments={"command": [0], "jammer": [], "decoy": [], "payload": [1, 2, 3, 4]},
            is_novel=False,
        ),
        network_metrics=metrics,
        asset_ids=["CMD-0", "A1", "A2", "A3", "A4"],
        domain_labels=["air", "air", "air", "cyber", "air"],
    )
    assert plan.strategy == "HIERARCHICAL_DECAPITATION"
    assert plan.priority_targets[0] == "CMD-0"

    if not di.TORCH_AVAILABLE:
        with pytest.raises(ImportError, match="PyTorch is required"):
            di.MultiDomainThreatGNN()


def test_validation_threshold_evaluation_and_full_suite():
    """Validation evaluator must distinguish PASS, genuine MARGINAL boundaries, and FAIL."""
    from simulation.validation import PerformanceValidator, ValidationStatus

    validator = PerformanceValidator()

    # Unit-interval bounded metrics (Pd >= 0.95, fidelity >= 0.90)
    status, _ = validator._evaluate_requirement(0.97, 0.95, ">=")
    assert status == ValidationStatus.PASS
    status_border, _ = validator._evaluate_requirement(0.952, 0.95, ">=")
    assert status_border == ValidationStatus.MARGINAL
    status_fail, _ = validator._evaluate_requirement(0.90, 0.95, ">=")
    assert status_fail == ValidationStatus.FAIL

    # Tolerance-band metrics (exact match is full headroom PASS; near tolerance boundary is MARGINAL)
    status_exact, margin_exact = validator._evaluate_requirement(0.50, 0.50, "==", tolerance=0.1)
    assert status_exact == ValidationStatus.PASS
    assert margin_exact == pytest.approx(100.0)
    status_edge, _ = validator._evaluate_requirement(0.595, 0.50, "==", tolerance=0.1)
    assert status_edge == ValidationStatus.MARGINAL

    # Full validation suite
    np.random.seed(42)
    report = validator.run_full_validation()
    assert report.overall_status == ValidationStatus.PASS
    assert report.fail_count == 0
    assert report.pass_count == len(report.results) == 7


def test_mil_std_compliance_enum_alignment():
    """Compliance status matching must align with ComplianceStatus.COMPLIANT."""
    from simulation.mil_std_docs import ComplianceStatus, MILSTDComplianceMatrix

    matrix = MILSTDComplianceMatrix()
    compliant_count = sum(1 for r in matrix.requirements if r.status == ComplianceStatus.COMPLIANT)
    assert compliant_count > 0
    assert matrix.calculate_compliance_percentage() > 80.0


def test_coastal_defense_station_initialization():
    """Ensure CoastalDefenseSystem logs self.coverage_km cleanly without NameError."""
    from qemws_core.maritime.maritime_system import CoastalDefenseSystem

    station = CoastalDefenseSystem("Visakhapatnam-01", (17.6868, 83.2185), coverage_nm=50.0)
    assert station.coverage_km == pytest.approx(50.0 * 1.852)


def test_platform_classification_all_scenarios_pass():
    """PlatformClassificationTester must pass all 10 scenarios with 0 failures and 0 warnings."""
    from tests.test_platform_classification import PlatformClassificationTester, TestStatus

    np.random.seed(42)
    tester = PlatformClassificationTester()
    tester.run_all_tests()

    failed = [r.name for r in tester.results if r.status == TestStatus.FAILED]
    warned = [r.name for r in tester.results if r.status == TestStatus.WARNING]
    assert failed == []
    assert warned == []
    assert len(tester.results) == 10
