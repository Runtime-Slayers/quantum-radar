"""
DefenseNetFlow-AI: Threat Network Classifier

This module implements the threat classification and 
intervention recommendation engine.
"""

from __future__ import annotations

from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum

try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:  # pragma: no cover - fallback when optional torch extra is omitted
    TORCH_AVAILABLE = False
    torch = None  # type: ignore[assignment]


class ThreatType(Enum):
    """Supported coordinated multi-domain threat types."""
    UNKNOWN = "unknown"
    HIERARCHICAL_COMMAND = "hierarchical_command"
    CYBER_PHYSICAL = "cyber_physical"
    SWARM_SATURATION = "swarm_saturation"
    COORDINATED_FORMATION = "coordinated_formation"
    DECOY_DECEPTION = "decoy_deception"
    COMMS_RELAY_NETWORK = "comms_relay_network"


class SeverityLevel(Enum):
    """Threat network severity ratings."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class ThreatSignature:
    """Signature profile for a coordinated threat topology."""
    threat_type: ThreatType
    severity: SeverityLevel
    strategy: str


THREAT_SIGNATURES: Dict[ThreatType, ThreatSignature] = {
    ThreatType.HIERARCHICAL_COMMAND: ThreatSignature(
        ThreatType.HIERARCHICAL_COMMAND, SeverityLevel.CRITICAL, "target_master_first"
    ),
    ThreatType.CYBER_PHYSICAL: ThreatSignature(
        ThreatType.CYBER_PHYSICAL, SeverityLevel.HIGH, "target_cyber_first"
    ),
    ThreatType.SWARM_SATURATION: ThreatSignature(
        ThreatType.SWARM_SATURATION, SeverityLevel.HIGH, "intercept_all_simultaneously"
    ),
    ThreatType.COORDINATED_FORMATION: ThreatSignature(
        ThreatType.COORDINATED_FORMATION, SeverityLevel.HIGH, "intercept_formation_leader_first"
    ),
    ThreatType.DECOY_DECEPTION: ThreatSignature(
        ThreatType.DECOY_DECEPTION, SeverityLevel.MEDIUM, "identify_and_target_real_threat"
    ),
    ThreatType.COMMS_RELAY_NETWORK: ThreatSignature(
        ThreatType.COMMS_RELAY_NETWORK, SeverityLevel.HIGH, "disrupt_communication_links"
    ),
}


def classify_threat_signature(
    network_metrics: Dict,
) -> Tuple[ThreatType, float, Optional[ThreatSignature]]:
    """Heuristic signature classifier from graph topology metrics."""
    num_nodes = int(network_metrics.get("num_nodes", 0) or 0)
    density = float(network_metrics.get("density", 0.0) or 0.0)
    has_master = network_metrics.get("master_node_id") is not None
    cyber_ratio = float(network_metrics.get("cyber_ratio", 0.0) or 0.0)
    decoy_ratio = float(network_metrics.get("decoy_ratio", 0.0) or 0.0)

    if cyber_ratio > 0.25:
        ttype, conf = ThreatType.CYBER_PHYSICAL, 0.86
    elif has_master and num_nodes >= 3:
        ttype, conf = ThreatType.HIERARCHICAL_COMMAND, 0.88
    elif num_nodes >= 6 and density >= 0.45:
        ttype, conf = ThreatType.SWARM_SATURATION, 0.84
    elif decoy_ratio > 0.3:
        ttype, conf = ThreatType.DECOY_DECEPTION, 0.80
    elif density >= 0.35:
        ttype, conf = ThreatType.COORDINATED_FORMATION, 0.82
    elif num_nodes >= 2:
        ttype, conf = ThreatType.COMMS_RELAY_NETWORK, 0.78
    else:
        return ThreatType.UNKNOWN, 0.40, None

    return ttype, conf, THREAT_SIGNATURES.get(ttype)


def get_intercept_recommendation(threat_type: ThreatType, context: Dict) -> Dict:
    """Return baseline intercept strategy dictionary for a classified threat type."""
    sig = THREAT_SIGNATURES.get(threat_type)
    if sig is not None:
        return {"strategy": sig.strategy, "context": context}
    return {"strategy": "individual_asset_tracking", "context": context}


@dataclass
class ThreatClassificationResult:
    """Container for threat classification results."""
    threat_type: ThreatType
    confidence: float
    severity: SeverityLevel
    network_metrics: Dict
    role_assignments: Dict[str, List[int]]  # role -> node indices
    is_novel: bool
    
    def to_dict(self) -> Dict:
        return {
            'threat_type': self.threat_type.value,
            'confidence': self.confidence,
            'severity': self.severity.value,
            'network_metrics': self.network_metrics,
            'role_assignments': self.role_assignments,
            'is_novel': self.is_novel
        }


@dataclass
class InterventionPlan:
    """Container for intervention recommendations."""
    strategy: str
    priority_targets: List[str]  # Asset IDs in intercept order
    rationale: str
    time_criticality: str  # "IMMEDIATE", "URGENT", "STANDARD"
    resources_required: List[str]
    success_probability: float
    
    def to_dict(self) -> Dict:
        return {
            'strategy': self.strategy,
            'priority_targets': self.priority_targets,
            'rationale': self.rationale,
            'time_criticality': self.time_criticality,
            'resources_required': self.resources_required,
            'success_probability': self.success_probability
        }


class ThreatNetworkClassifier:
    """
    Classify threat networks and generate intervention recommendations.
    
    Combines model outputs with signature matching for robust
    threat classification.
    """
    
    def __init__(
        self,
        threat_threshold: float = 0.7,
        novel_threshold: float = 0.5
    ):
        self.threat_threshold = threat_threshold
        self.novel_threshold = novel_threshold
        self.role_names = ['jammer', 'decoy', 'command', 'payload']
    
    def classify(
        self,
        threat_scores: torch.Tensor,
        role_probabilities: torch.Tensor,
        network_embedding: torch.Tensor,
        network_metrics: Dict,
        asset_ids: List[str]
    ) -> ThreatClassificationResult:
        """
        Classify the threat network.
        
        Args:
            threat_scores: Per-asset threat scores [N, 1]
            role_probabilities: Per-asset role probs [N, num_roles]
            network_embedding: Global network embedding
            network_metrics: Network topology metrics
            asset_ids: Asset identifiers
            
        Returns:
            ThreatClassificationResult
        """
        # Determine if this is a threat network
        max_threat = threat_scores.max().item()
        
        if max_threat < self.threat_threshold:
            return ThreatClassificationResult(
                threat_type=ThreatType.UNKNOWN,
                confidence=1.0 - max_threat,
                severity=SeverityLevel.LOW,
                network_metrics=network_metrics,
                role_assignments={role: [] for role in self.role_names},
                is_novel=False
            )
        
        # Classify threat type based on network metrics
        threat_type, confidence, signature = classify_threat_signature(network_metrics)
        
        # Determine if novel
        is_novel = confidence < self.novel_threshold
        
        # Get severity
        if signature:
            severity = signature.severity
        else:
            severity = SeverityLevel.HIGH if max_threat > 0.9 else SeverityLevel.MEDIUM
        
        # Assign roles to nodes
        role_assignments = self._assign_roles(role_probabilities, asset_ids)
        
        return ThreatClassificationResult(
            threat_type=threat_type,
            confidence=confidence,
            severity=severity,
            network_metrics=network_metrics,
            role_assignments=role_assignments,
            is_novel=is_novel
        )
    
    def _assign_roles(
        self,
        role_probabilities: torch.Tensor,
        asset_ids: List[str]
    ) -> Dict[str, List[int]]:
        """Assign roles to nodes based on probabilities."""
        assignments = {role: [] for role in self.role_names}
        
        # Get most likely role for each node
        roles = role_probabilities.argmax(dim=-1)
        
        for i, role_idx in enumerate(roles):
            role_name = self.role_names[role_idx]
            assignments[role_name].append(i)
        
        return assignments


class InterventionRecommendationEngine:
    """
    Generate optimal intervention recommendations for threat networks.
    
    Analyzes network structure to determine:
        - Critical nodes to neutralize
        - Optimal intercept sequence
        - Resource requirements
        - Time criticality
    """
    
    def __init__(self):
        self.strategies = {
            'target_master_first': self._strategy_target_master,
            'target_cyber_first': self._strategy_target_cyber,
            'intercept_all_simultaneously': self._strategy_simultaneous,
            'intercept_formation_leader_first': self._strategy_formation_leader,
            'identify_and_target_real_threat': self._strategy_deception,
            'disrupt_communication_links': self._strategy_comms_disruption
        }
    
    def generate_plan(
        self,
        classification: ThreatClassificationResult,
        network_metrics: Dict,
        asset_ids: List[str],
        domain_labels: List[str]
    ) -> InterventionPlan:
        """
        Generate intervention plan based on threat classification.
        
        Args:
            classification: Threat classification result
            network_metrics: Network analysis metrics
            asset_ids: Asset identifiers
            domain_labels: Domain labels per asset
            
        Returns:
            InterventionPlan
        """
        # Get base recommendation from signature
        base_recommendation = get_intercept_recommendation(
            classification.threat_type,
            {
                'master_node_id': network_metrics.get('master_node_id'),
                'cyber_node_ids': [i for i, d in enumerate(domain_labels) if d == 'cyber'],
                'all_asset_ids': list(range(len(asset_ids))),
                'formation_leader_id': network_metrics.get('master_node_id', 0)
            }
        )
        
        strategy = base_recommendation.get('strategy', 'individual_asset_tracking')
        
        # Generate detailed plan using appropriate strategy
        if strategy in self.strategies:
            plan = self.strategies[strategy](
                classification, network_metrics, asset_ids, domain_labels
            )
        else:
            plan = self._strategy_default(
                classification, network_metrics, asset_ids, domain_labels
            )
        
        return plan
    
    def _strategy_target_master(
        self,
        classification: ThreatClassificationResult,
        network_metrics: Dict,
        asset_ids: List[str],
        domain_labels: List[str]
    ) -> InterventionPlan:
        """Target hierarchical command node first."""
        master_idx = network_metrics.get('master_node_id')
        
        if master_idx is not None:
            priority_targets = [asset_ids[master_idx]]
            # Add remaining targets in order of centrality
            remaining = [aid for i, aid in enumerate(asset_ids) if i != master_idx]
            priority_targets.extend(remaining)
        else:
            priority_targets = asset_ids
        
        return InterventionPlan(
            strategy="HIERARCHICAL_DECAPITATION",
            priority_targets=priority_targets,
            rationale="Neutralize command node to break coordination chain. "
                     "Subordinate assets will lose coordination capability.",
            time_criticality="IMMEDIATE",
            resources_required=["Electronic Warfare", "Kinetic Intercept"],
            success_probability=0.85
        )
    
    def _strategy_target_cyber(
        self,
        classification: ThreatClassificationResult,
        network_metrics: Dict,
        asset_ids: List[str],
        domain_labels: List[str]
    ) -> InterventionPlan:
        """Target cyber nodes first in cyber-physical attack."""
        cyber_indices = [i for i, d in enumerate(domain_labels) if d == 'cyber']
        physical_indices = [i for i, d in enumerate(domain_labels) if d != 'cyber']
        
        priority_targets = [asset_ids[i] for i in cyber_indices]
        priority_targets.extend([asset_ids[i] for i in physical_indices])
        
        return InterventionPlan(
            strategy="CYBER_FIRST_NEUTRALIZATION",
            priority_targets=priority_targets,
            rationale="Disrupt cyber command channel before physical assets can execute. "
                     "Physical assets will lose coordination without cyber backbone.",
            time_criticality="IMMEDIATE",
            resources_required=["Cyber Defense", "Network Isolation", "Kinetic Intercept"],
            success_probability=0.80
        )
    
    def _strategy_simultaneous(
        self,
        classification: ThreatClassificationResult,
        network_metrics: Dict,
        asset_ids: List[str],
        domain_labels: List[str]
    ) -> InterventionPlan:
        """Coordinate simultaneous intercept of all assets."""
        return InterventionPlan(
            strategy="COORDINATED_SIMULTANEOUS_INTERCEPT",
            priority_targets=asset_ids,  # All targets simultaneously
            rationale="Distributed timing attack requires simultaneous neutralization. "
                     "Sequential intercept allows remaining assets to execute attack.",
            time_criticality="IMMEDIATE",
            resources_required=["Multiple Interceptors", "Coordinated Fire Control"],
            success_probability=0.75
        )
    
    def _strategy_formation_leader(
        self,
        classification: ThreatClassificationResult,
        network_metrics: Dict,
        asset_ids: List[str],
        domain_labels: List[str]
    ) -> InterventionPlan:
        """Target swarm formation leader."""
        leader_idx = classification.role_assignments.get('command', [0])[0] if classification.role_assignments.get('command') else 0
        
        priority_targets = [asset_ids[leader_idx]]
        remaining = [aid for i, aid in enumerate(asset_ids) if i != leader_idx]
        priority_targets.extend(remaining)
        
        return InterventionPlan(
            strategy="SWARM_LEADER_ELIMINATION",
            priority_targets=priority_targets,
            rationale="Formation leader maintains swarm cohesion. "
                     "Elimination causes swarm fragmentation.",
            time_criticality="URGENT",
            resources_required=["Precision Intercept", "Electronic Warfare"],
            success_probability=0.82
        )
    
    def _strategy_deception(
        self,
        classification: ThreatClassificationResult,
        network_metrics: Dict,
        asset_ids: List[str],
        domain_labels: List[str]
    ) -> InterventionPlan:
        """Identify and target real threat in deception pattern."""
        # Decoys are likely high-visibility, payloads are stealthy
        decoy_indices = classification.role_assignments.get('decoy', [])
        payload_indices = classification.role_assignments.get('payload', [])
        
        # Prioritize payloads over decoys
        priority_targets = [asset_ids[i] for i in payload_indices]
        priority_targets.extend([asset_ids[i] for i in decoy_indices])
        
        # Add any remaining
        assigned = set(decoy_indices + payload_indices)
        priority_targets.extend([aid for i, aid in enumerate(asset_ids) if i not in assigned])
        
        return InterventionPlan(
            strategy="DECEPTION_COUNTER",
            priority_targets=priority_targets,
            rationale="Deception pattern detected. Real threat assets (payloads) prioritized. "
                     "Ignore decoys until real threats neutralized.",
            time_criticality="IMMEDIATE",
            resources_required=["Target Discrimination", "Precision Intercept"],
            success_probability=0.78
        )
    
    def _strategy_comms_disruption(
        self,
        classification: ThreatClassificationResult,
        network_metrics: Dict,
        asset_ids: List[str],
        domain_labels: List[str]
    ) -> InterventionPlan:
        """Disrupt communication links in reconnaissance network."""
        # Target jammers first to disrupt comms
        jammer_indices = classification.role_assignments.get('jammer', [])
        
        priority_targets = [asset_ids[i] for i in jammer_indices]
        remaining = [aid for i, aid in enumerate(asset_ids) if i not in jammer_indices]
        priority_targets.extend(remaining)
        
        return InterventionPlan(
            strategy="COMMUNICATIONS_DISRUPTION",
            priority_targets=priority_targets,
            rationale="Reconnaissance network relies on data relay. "
                     "Disrupting communications fragments intelligence gathering.",
            time_criticality="URGENT",
            resources_required=["Electronic Warfare", "Signal Jamming"],
            success_probability=0.88
        )
    
    def _strategy_default(
        self,
        classification: ThreatClassificationResult,
        network_metrics: Dict,
        asset_ids: List[str],
        domain_labels: List[str]
    ) -> InterventionPlan:
        """Default strategy for unknown threat patterns."""
        return InterventionPlan(
            strategy="STANDARD_INTERCEPT",
            priority_targets=asset_ids,
            rationale="Unknown threat pattern. Apply standard intercept protocol "
                     "while gathering additional intelligence.",
            time_criticality="STANDARD",
            resources_required=["Standard Intercept Assets", "Surveillance"],
            success_probability=0.70
        )


def classify_and_recommend(
    model_output,
    graph,
    asset_ids: List[str],
    domain_labels: List[str]
) -> Tuple[ThreatClassificationResult, InterventionPlan]:
    """
    High-level function to classify threat and generate intervention plan.
    
    Args:
        model_output: Output from MultiDomainThreatGNN
        graph: ThreatGraph object
        asset_ids: Asset identifiers
        domain_labels: Domain labels
        
    Returns:
        Tuple of (classification, intervention_plan)
    """
    from ..data.graph_builder import NetworkAnalyzer
    
    # Compute network metrics
    network_metrics = NetworkAnalyzer.compute_network_metrics(graph)
    
    # Classify threat
    classifier = ThreatNetworkClassifier()
    classification = classifier.classify(
        threat_scores=model_output.threat_scores,
        role_probabilities=model_output.role_probabilities,
        network_embedding=model_output.network_embedding,
        network_metrics=network_metrics,
        asset_ids=asset_ids
    )
    
    # Generate intervention plan
    recommender = InterventionRecommendationEngine()
    intervention_plan = recommender.generate_plan(
        classification=classification,
        network_metrics=network_metrics,
        asset_ids=asset_ids,
        domain_labels=domain_labels
    )
    
    return classification, intervention_plan


# Public alias exported by defensenet_integration.__init__
ThreatClassifier = ThreatNetworkClassifier
