"""
DefenseNetFlow-AI: Intervention Recommendation Engine

This module provides detailed intervention planning and
resource allocation for threat network neutralization.
"""

import torch
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass
class InterceptSequence:
    """Sequence of intercept actions."""
    target_id: str
    action: str
    timing: str
    resources: List[str]
    success_criteria: str
    fallback_action: str


@dataclass
class DetailedInterventionPlan:
    """Comprehensive intervention plan."""
    threat_id: str
    classification: str
    severity: str
    intercept_sequences: List[InterceptSequence]
    total_time_estimate: timedelta
    resource_summary: Dict[str, int]
    risk_assessment: str
    coordination_requirements: List[str]
    commander_notes: str


class InterventionPlanner:
    """
    Generate detailed intervention plans with timing and resources.
    """
    
    def __init__(self):
        self.resource_library = {
            'kinetic_intercept': {
                'name': 'Kinetic Interceptor',
                'time_to_deploy': timedelta(seconds=30),
                'effectiveness': 0.95
            },
            'electronic_warfare': {
                'name': 'EW System',
                'time_to_deploy': timedelta(seconds=5),
                'effectiveness': 0.85
            },
            'cyber_countermeasure': {
                'name': 'Cyber Defense Suite',
                'time_to_deploy': timedelta(seconds=2),
                'effectiveness': 0.90
            },
            'signal_jamming': {
                'name': 'Signal Jammer',
                'time_to_deploy': timedelta(seconds=10),
                'effectiveness': 0.80
            }
        }
    
    def plan_intercept_sequence(
        self,
        threat_type: str,
        asset_ids: List[str],
        role_assignments: Dict[str, List[int]],
        network_metrics: Dict
    ) -> List[InterceptSequence]:
        """
        Generate ordered intercept sequence.
        
        Args:
            threat_type: Type of threat
            asset_ids: Asset identifiers
            role_assignments: Role to asset mapping
            network_metrics: Network analysis results
            
        Returns:
            List of InterceptSequence actions
        """
        sequences = []
        
        if threat_type == 'hierarchical_command':
            sequences = self._plan_hierarchical_intercept(
                asset_ids, role_assignments, network_metrics
            )
        elif threat_type == 'coordinated_swarm':
            sequences = self._plan_swarm_intercept(
                asset_ids, role_assignments, network_metrics
            )
        elif threat_type == 'cyber_physical_attack':
            sequences = self._plan_cyber_physical_intercept(
                asset_ids, role_assignments, network_metrics
            )
        elif threat_type == 'distributed_timing_attack':
            sequences = self._plan_distributed_intercept(
                asset_ids, role_assignments, network_metrics
            )
        else:
            sequences = self._plan_default_intercept(asset_ids)
        
        return sequences
    
    def _plan_hierarchical_intercept(
        self,
        asset_ids: List[str],
        role_assignments: Dict[str, List[int]],
        network_metrics: Dict
    ) -> List[InterceptSequence]:
        """Plan intercept for hierarchical command structure."""
        sequences = []
        
        # Step 1: EW against command node
        command_nodes = role_assignments.get('command', [])
        if command_nodes:
            cmd_id = asset_ids[command_nodes[0]]
            sequences.append(InterceptSequence(
                target_id=cmd_id,
                action="ELECTRONIC_WARFARE_DISRUPTION",
                timing="T+0s",
                resources=['electronic_warfare', 'signal_jamming'],
                success_criteria="Command link disruption confirmed",
                fallback_action="Immediate kinetic intercept of command node"
            ))
            
            # Step 2: Kinetic intercept of command
            sequences.append(InterceptSequence(
                target_id=cmd_id,
                action="KINETIC_INTERCEPT",
                timing="T+5s",
                resources=['kinetic_intercept'],
                success_criteria="Command node neutralized",
                fallback_action="Secondary interceptor launch"
            ))
        
        # Step 3: Intercept subordinates
        other_indices = [i for i in range(len(asset_ids)) if i not in command_nodes]
        for i, idx in enumerate(other_indices):
            sequences.append(InterceptSequence(
                target_id=asset_ids[idx],
                action="KINETIC_INTERCEPT",
                timing=f"T+{10 + i*5}s",
                resources=['kinetic_intercept'],
                success_criteria="Subordinate asset neutralized",
                fallback_action="Track and re-engage"
            ))
        
        return sequences
    
    def _plan_swarm_intercept(
        self,
        asset_ids: List[str],
        role_assignments: Dict[str, List[int]],
        network_metrics: Dict
    ) -> List[InterceptSequence]:
        """Plan intercept for swarm formation."""
        sequences = []
        
        # Step 1: Signal jamming to disrupt swarm coordination
        sequences.append(InterceptSequence(
            target_id="SWARM_ALL",
            action="AREA_SIGNAL_JAMMING",
            timing="T+0s",
            resources=['signal_jamming'],
            success_criteria="Swarm coordination disrupted",
            fallback_action="Engage individual targets"
        ))
        
        # Step 2: Rapid engagement of all swarm members
        for i, aid in enumerate(asset_ids):
            sequences.append(InterceptSequence(
                target_id=aid,
                action="RAPID_KINETIC_INTERCEPT",
                timing=f"T+{5 + i*2}s",
                resources=['kinetic_intercept'],
                success_criteria="Swarm member neutralized",
                fallback_action="Re-engage with secondary"
            ))
        
        return sequences
    
    def _plan_cyber_physical_intercept(
        self,
        asset_ids: List[str],
        role_assignments: Dict[str, List[int]],
        network_metrics: Dict
    ) -> List[InterceptSequence]:
        """Plan intercept for cyber-physical attack."""
        sequences = []
        
        # Step 1: Cyber countermeasures
        sequences.append(InterceptSequence(
            target_id="CYBER_NETWORK",
            action="CYBER_COUNTERMEASURE_DEPLOYMENT",
            timing="T+0s",
            resources=['cyber_countermeasure'],
            success_criteria="Malicious traffic blocked",
            fallback_action="Network isolation"
        ))
        
        # Step 2: Isolate cyber nodes
        sequences.append(InterceptSequence(
            target_id="CYBER_NETWORK",
            action="NETWORK_ISOLATION",
            timing="T+2s",
            resources=['cyber_countermeasure'],
            success_criteria="Cyber nodes isolated from physical assets",
            fallback_action="Manual network disconnection"
        ))
        
        # Step 3: Intercept physical assets
        for i, aid in enumerate(asset_ids):
            sequences.append(InterceptSequence(
                target_id=aid,
                action="KINETIC_INTERCEPT",
                timing=f"T+{10 + i*5}s",
                resources=['kinetic_intercept'],
                success_criteria="Physical asset neutralized",
                fallback_action="Track and re-engage"
            ))
        
        return sequences
    
    def _plan_distributed_intercept(
        self,
        asset_ids: List[str],
        role_assignments: Dict[str, List[int]],
        network_metrics: Dict
    ) -> List[InterceptSequence]:
        """Plan intercept for distributed timing attack."""
        sequences = []
        
        # All interceptors launched simultaneously
        for aid in asset_ids:
            sequences.append(InterceptSequence(
                target_id=aid,
                action="SIMULTANEOUS_KINETIC_INTERCEPT",
                timing="T+0s",  # All at T+0
                resources=['kinetic_intercept'],
                success_criteria="Target neutralized before action execution",
                fallback_action="Emergency defensive measures"
            ))
        
        return sequences
    
    def _plan_default_intercept(
        self,
        asset_ids: List[str]
    ) -> List[InterceptSequence]:
        """Default sequential intercept plan."""
        sequences = []
        
        for i, aid in enumerate(asset_ids):
            sequences.append(InterceptSequence(
                target_id=aid,
                action="STANDARD_INTERCEPT",
                timing=f"T+{i*10}s",
                resources=['kinetic_intercept'],
                success_criteria="Target neutralized",
                fallback_action="Track and re-engage"
            ))
        
        return sequences
    
    def estimate_resources(
        self,
        sequences: List[InterceptSequence]
    ) -> Dict[str, int]:
        """Estimate total resources required."""
        resource_counts = {}
        
        for seq in sequences:
            for resource in seq.resources:
                if resource in resource_counts:
                    resource_counts[resource] += 1
                else:
                    resource_counts[resource] = 1
        
        return resource_counts
    
    def estimate_total_time(
        self,
        sequences: List[InterceptSequence]
    ) -> timedelta:
        """Estimate total operation time."""
        if not sequences:
            return timedelta(seconds=0)
        
        # Parse timing strings and find max
        max_time = 0
        for seq in sequences:
            timing = seq.timing
            if timing.startswith("T+"):
                time_str = timing[2:]
                if time_str.endswith("s"):
                    max_time = max(max_time, int(time_str[:-1]))
        
        # Add execution time buffer
        return timedelta(seconds=max_time + 30)
    
    def generate_detailed_plan(
        self,
        threat_id: str,
        threat_type: str,
        severity: str,
        asset_ids: List[str],
        role_assignments: Dict[str, List[int]],
        network_metrics: Dict
    ) -> DetailedInterventionPlan:
        """
        Generate comprehensive intervention plan.
        
        Args:
            threat_id: Unique threat identifier
            threat_type: Type of threat
            severity: Severity level
            asset_ids: Asset identifiers
            role_assignments: Role to asset mapping
            network_metrics: Network analysis
            
        Returns:
            DetailedInterventionPlan
        """
        # Generate intercept sequences
        sequences = self.plan_intercept_sequence(
            threat_type, asset_ids, role_assignments, network_metrics
        )
        
        # Estimate resources and time
        resources = self.estimate_resources(sequences)
        total_time = self.estimate_total_time(sequences)
        
        # Generate risk assessment
        risk = self._assess_risk(threat_type, severity, len(asset_ids))
        
        # Coordination requirements
        coordination = self._get_coordination_requirements(threat_type)
        
        # Commander notes
        notes = self._generate_commander_notes(threat_type, network_metrics)
        
        return DetailedInterventionPlan(
            threat_id=threat_id,
            classification=threat_type,
            severity=severity,
            intercept_sequences=sequences,
            total_time_estimate=total_time,
            resource_summary=resources,
            risk_assessment=risk,
            coordination_requirements=coordination,
            commander_notes=notes
        )
    
    def _assess_risk(
        self,
        threat_type: str,
        severity: str,
        num_assets: int
    ) -> str:
        """Assess operational risk."""
        if severity == "CRITICAL" and num_assets > 5:
            return "HIGH - Multiple critical threats requiring coordinated response"
        elif severity == "CRITICAL":
            return "MEDIUM-HIGH - Critical threat level with manageable asset count"
        elif num_assets > 10:
            return "MEDIUM - Large number of assets increases engagement complexity"
        else:
            return "STANDARD - Threat within normal operational parameters"
    
    def _get_coordination_requirements(
        self,
        threat_type: str
    ) -> List[str]:
        """Get coordination requirements for threat type."""
        requirements = {
            'hierarchical_command': [
                "Coordinate EW and kinetic assets",
                "Establish command link monitoring",
                "Prepare rapid re-engagement capability"
            ],
            'coordinated_swarm': [
                "Area defense coordination",
                "Multiple interceptor synchronization",
                "Swarm tracking hand-off protocols"
            ],
            'cyber_physical_attack': [
                "Cyber-kinetic coordination",
                "Network operations center integration",
                "Physical-cyber timing synchronization"
            ],
            'distributed_timing_attack': [
                "Simultaneous engagement coordination",
                "Fire control synchronization",
                "Backup interceptor readiness"
            ]
        }
        
        return requirements.get(threat_type, ["Standard engagement coordination"])
    
    def _generate_commander_notes(
        self,
        threat_type: str,
        network_metrics: Dict
    ) -> str:
        """Generate tactical notes for commander."""
        notes = []
        
        if network_metrics.get('has_hierarchical_structure'):
            notes.append("Network shows clear command hierarchy - prioritize C2 disruption")
        
        if network_metrics.get('is_swarm_like'):
            notes.append("Swarm behavior detected - expect coordinated evasive maneuvers")
        
        if network_metrics.get('num_components', 1) > 1:
            notes.append(f"Multiple sub-networks detected ({network_metrics['num_components']}) - may require parallel engagement")
        
        if network_metrics.get('clustering_coefficient', 0) > 0.7:
            notes.append("High clustering indicates tight coordination - disruption of any node may cascade")
        
        if not notes:
            notes.append("Standard threat profile - apply standard engagement procedures")
        
        return " | ".join(notes)
