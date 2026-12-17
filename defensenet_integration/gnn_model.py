"""
DefenseNetFlow-AI: Multi-Domain Threat GNN Model

This module implements the core Graph Neural Network for detecting
coordinated threat networks across airspace, maritime, and cyber domains.

Architecture:
- Domain-specific encoders for each sensor type
- GraphSAGE layers for spatial aggregation
- Graph Attention for coordination signal weighting
- LSTM for temporal evolution modeling
"""

from __future__ import annotations

import types
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass

try:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
    TORCH_AVAILABLE = True
except ImportError:  # pragma: no cover - verified explicitly when torch is absent
    TORCH_AVAILABLE = False
    torch = None  # type: ignore[assignment]
    F = None  # type: ignore[assignment]

    class _TorchStubModule:
        def __init__(self, *args, **kwargs):
            raise ImportError(
                "PyTorch is required for DefenseNet GNN neural modules. "
                "Install optional AI dependencies with: pip install -e '.[ai]'"
            )

    nn = types.SimpleNamespace(Module=_TorchStubModule)  # type: ignore[assignment]


@dataclass
class ThreatNetworkOutput:
    """Output container for threat network analysis."""
    threat_scores: torch.Tensor          # Per-asset threat scores [N, 1]
    role_probabilities: torch.Tensor     # Per-asset role probabilities [N, num_roles]
    network_embedding: torch.Tensor      # Overall network embedding
    coordination_scores: torch.Tensor    # Edge coordination scores
    attention_weights: torch.Tensor      # Attention weights for interpretability


class DomainEncoder(nn.Module):
    """
    Domain-specific feature encoder.
    
    Transforms raw sensor features into a common hidden space
    while preserving domain-specific characteristics.
    """
    
    def __init__(self, input_dim: int, hidden_dim: int, dropout: float = 0.1):
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.ReLU()
        )
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.encoder(x)


class GraphSAGELayer(nn.Module):
    """
    GraphSAGE layer for neighborhood aggregation.
    
    Aggregates features from neighboring nodes to capture
    spatial coordination patterns.
    """
    
    def __init__(self, in_dim: int, out_dim: int, aggregator: str = 'mean'):
        super().__init__()
        self.aggregator = aggregator
        
        # Transformation for self features
        self.self_linear = nn.Linear(in_dim, out_dim)
        
        # Transformation for neighbor features
        self.neighbor_linear = nn.Linear(in_dim, out_dim)
        
        # Combined transformation
        self.combine_linear = nn.Linear(out_dim * 2, out_dim)
        
        self.layer_norm = nn.LayerNorm(out_dim)
        
    def forward(self, x: torch.Tensor, edge_index: torch.Tensor) -> torch.Tensor:
        """
        Args:
            x: Node features [N, in_dim]
            edge_index: Edge indices [2, E]
            
        Returns:
            Updated node features [N, out_dim]
        """
        num_nodes = x.size(0)
        
        # Self transformation
        self_features = self.self_linear(x)
        
        # Aggregate neighbor features
        row, col = edge_index
        
        # Gather neighbor features
        neighbor_features = x[col]  # [E, in_dim]
        
        # Aggregate by mean (can extend to other aggregators)
        aggregated = torch.zeros(num_nodes, x.size(1), device=x.device)
        counts = torch.zeros(num_nodes, 1, device=x.device)
        
        aggregated.scatter_add_(0, row.unsqueeze(1).expand(-1, x.size(1)), neighbor_features)
        counts.scatter_add_(0, row.unsqueeze(1), torch.ones_like(row, dtype=torch.float).unsqueeze(1))
        counts = counts.clamp(min=1)  # Avoid division by zero
        
        aggregated = aggregated / counts
        
        # Transform aggregated neighbors
        neighbor_out = self.neighbor_linear(aggregated)
        
        # Combine self and neighbor features
        combined = torch.cat([self_features, neighbor_out], dim=-1)
        out = self.combine_linear(combined)
        
        out = self.layer_norm(out)
        out = F.relu(out)
        
        return out


class GraphAttentionLayer(nn.Module):
    """
    Graph Attention layer for weighted coordination signals.
    
    Learns attention weights to identify which coordination
    relationships are most important for threat detection.
    """
    
    def __init__(self, in_dim: int, out_dim: int, num_heads: int = 4, dropout: float = 0.1):
        super().__init__()
        self.num_heads = num_heads
        self.head_dim = out_dim // num_heads
        
        assert out_dim % num_heads == 0, "out_dim must be divisible by num_heads"
        
        # Query, Key, Value projections
        self.q_linear = nn.Linear(in_dim, out_dim)
        self.k_linear = nn.Linear(in_dim, out_dim)
        self.v_linear = nn.Linear(in_dim, out_dim)
        
        # Output projection
        self.out_linear = nn.Linear(out_dim, out_dim)
        
        self.dropout = nn.Dropout(dropout)
        self.layer_norm = nn.LayerNorm(out_dim)
        
        # Attention score storage for interpretability
        self.attention_weights = None
        
    def forward(self, x: torch.Tensor, edge_index: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        """
        Args:
            x: Node features [N, in_dim]
            edge_index: Edge indices [2, E]
            
        Returns:
            Tuple of (updated features [N, out_dim], attention_weights [E, num_heads])
        """
        num_nodes = x.size(0)
        
        # Compute Q, K, V
        Q = self.q_linear(x).view(num_nodes, self.num_heads, self.head_dim)
        K = self.k_linear(x).view(num_nodes, self.num_heads, self.head_dim)
        V = self.v_linear(x).view(num_nodes, self.num_heads, self.head_dim)
        
        row, col = edge_index
        
        # Compute attention scores for edges
        q_i = Q[row]  # [E, num_heads, head_dim]
        k_j = K[col]  # [E, num_heads, head_dim]
        
        # Scaled dot-product attention
        attention_scores = (q_i * k_j).sum(dim=-1) / (self.head_dim ** 0.5)  # [E, num_heads]
        
        # Softmax over neighbors (per node)
        attention_weights_sparse = F.softmax(attention_scores, dim=0)  # Simplified
        
        self.attention_weights = attention_weights_sparse
        
        # Aggregate weighted values
        v_j = V[col]  # [E, num_heads, head_dim]
        weighted_values = v_j * attention_weights_sparse.unsqueeze(-1)  # [E, num_heads, head_dim]
        
        # Aggregate to nodes
        out = torch.zeros(num_nodes, self.num_heads, self.head_dim, device=x.device)
        out.scatter_add_(0, row.unsqueeze(1).unsqueeze(2).expand(-1, self.num_heads, self.head_dim), weighted_values)
        
        # Reshape and project
        out = out.view(num_nodes, -1)  # [N, out_dim]
        out = self.out_linear(out)
        out = self.dropout(out)
        out = self.layer_norm(out + x[:, :out.size(1)] if x.size(1) >= out.size(1) else out)
        
        return out, attention_weights_sparse


class TemporalLSTM(nn.Module):
    """
    LSTM module for temporal evolution modeling.
    
    Captures how coordination patterns evolve over time,
    critical for detecting attack sequencing.
    """
    
    def __init__(self, input_dim: int, hidden_dim: int, num_layers: int = 2, dropout: float = 0.2):
        super().__init__()
        self.lstm = nn.LSTM(
            input_size=input_dim,
            hidden_size=hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0,
            bidirectional=False
        )
        
        self.layer_norm = nn.LayerNorm(hidden_dim)
        
    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        """
        Args:
            x: Temporal sequence [N, T, input_dim]
            
        Returns:
            Tuple of (sequence output [N, T, hidden_dim], final hidden state [N, hidden_dim])
        """
        output, (h_n, c_n) = self.lstm(x)
        final_hidden = h_n[-1]  # Last layer hidden state
        final_hidden = self.layer_norm(final_hidden)
        
        return output, final_hidden


class MultiDomainThreatGNN(nn.Module):
    """
    Multi-Domain Threat Graph Neural Network.
    
    Detects coordinated threat networks across airspace, maritime,
    and cyber domains using spatio-temporal graph analysis.
    
    Architecture:
        1. Domain-specific encoders transform sensor features
        2. GraphSAGE aggregates neighborhood information
        3. Graph Attention weights coordination signals
        4. LSTM models temporal evolution
        5. Output heads produce threat scores and role classifications
    """
    
    def __init__(
        self,
        node_features: int = 32,
        hidden_dim: int = 128,
        num_domains: int = 3,
        num_gnn_layers: int = 2,
        attention_heads: int = 4,
        lstm_layers: int = 2,
        num_roles: int = 4,  # jammer, decoy, command, payload
        dropout: float = 0.2
    ):
        super().__init__()
        
        self.hidden_dim = hidden_dim
        self.num_roles = num_roles
        
        # Domain-specific encoders
        # Airspace: position(3), velocity(3), acceleration(3), RF features(3), radar_cross_section(1), altitude(1), heading(1)
        # Maritime: position(2), velocity(2), heading(1), size(1), AIS_data(3), sonar(2), RF(1)
        # Cyber: network_position(2), traffic_volume(1), connection_count(1), protocol_dist(2), anomaly_scores(2)
        
        self.domain_encoders = nn.ModuleDict({
            'airspace': DomainEncoder(15, hidden_dim, dropout),
            'maritime': DomainEncoder(12, hidden_dim, dropout),
            'cyber': DomainEncoder(8, hidden_dim, dropout)
        })
        
        # Domain embedding for domain-aware processing
        self.domain_embedding = nn.Embedding(num_domains, hidden_dim)
        
        # Graph neural network layers
        self.gnn_layers = nn.ModuleList([
            GraphSAGELayer(hidden_dim, hidden_dim) 
            for _ in range(num_gnn_layers)
        ])
        
        # Graph attention layer
        self.attention_layer = GraphAttentionLayer(
            hidden_dim, hidden_dim, 
            num_heads=attention_heads,
            dropout=dropout
        )
        
        # Temporal modeling
        self.temporal_lstm = TemporalLSTM(
            hidden_dim, hidden_dim,
            num_layers=lstm_layers,
            dropout=dropout
        )
        
        # Feature combination layer
        self.combine_layer = nn.Sequential(
            nn.Linear(hidden_dim * 3, hidden_dim),  # spatial + attention + temporal
            nn.LayerNorm(hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout)
        )
        
        # Threat scoring head (per-asset)
        self.threat_head = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim // 2, 1),
            nn.Sigmoid()
        )
        
        # Role classification head (per-asset)
        # Roles: 0=jammer, 1=decoy, 2=command, 3=payload
        self.role_head = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim // 2, num_roles),
            nn.Softmax(dim=-1)
        )
        
        # Network embedding head (global)
        self.network_head = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim)
        )
        
        # Edge coordination scoring
        self.edge_scorer = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, 1),
            nn.Sigmoid()
        )
        
    def encode_nodes(
        self, 
        node_features: torch.Tensor,
        domain_labels: List[str]
    ) -> torch.Tensor:
        """
        Encode nodes using domain-specific encoders.
        
        Args:
            node_features: Raw node features [N, feature_dim]
            domain_labels: List of domain labels per node
            
        Returns:
            Encoded node features [N, hidden_dim]
        """
        encoded = []
        domain_to_idx = {'airspace': 0, 'maritime': 1, 'cyber': 2}
        
        # Feature dimensions per domain
        domain_dims = {'airspace': 15, 'maritime': 12, 'cyber': 8}
        
        for i, domain in enumerate(domain_labels):
            features = node_features[i]
            
            # Trim features to match domain-specific size
            dim = domain_dims.get(domain, 15)
            features = features[:dim]
            
            # Encode through domain-specific encoder
            encoded_feat = self.domain_encoders[domain](features.unsqueeze(0)).squeeze(0)
            
            # Add domain embedding
            domain_idx = torch.tensor([domain_to_idx[domain]], device=features.device)
            domain_emb = self.domain_embedding(domain_idx).squeeze(0)
            
            encoded.append(encoded_feat + domain_emb)
        
        return torch.stack(encoded)
    
    def forward(
        self,
        nodes: torch.Tensor,
        edge_index: torch.Tensor,
        domain_labels: List[str],
        temporal_sequence: Optional[torch.Tensor] = None
    ) -> ThreatNetworkOutput:
        """
        Forward pass for threat network detection.
        
        Args:
            nodes: Node features [N, feature_dim] - pre-encoded or raw
            edge_index: Edge indices [2, E]
            domain_labels: Domain label for each node
            temporal_sequence: Temporal feature sequence [N, T, feature_dim]
            
        Returns:
            ThreatNetworkOutput containing all predictions
        """
        num_nodes = nodes.size(0)
        device = nodes.device
        
        # Encode nodes if not already encoded
        if nodes.size(1) != self.hidden_dim:
            node_embeddings = self.encode_nodes(nodes, domain_labels)
        else:
            node_embeddings = nodes
        
        # GraphSAGE layers for spatial aggregation
        spatial_features = node_embeddings
        for gnn_layer in self.gnn_layers:
            spatial_features = gnn_layer(spatial_features, edge_index)
        
        # Graph Attention for coordination weighting
        attention_features, attention_weights = self.attention_layer(spatial_features, edge_index)
        
        # Temporal modeling
        if temporal_sequence is not None:
            _, temporal_features = self.temporal_lstm(temporal_sequence)
        else:
            # If no temporal data, use zeros
            temporal_features = torch.zeros(num_nodes, self.hidden_dim, device=device)
        
        # Combine all features
        combined = torch.cat([
            spatial_features,
            attention_features,
            temporal_features
        ], dim=-1)
        
        combined = self.combine_layer(combined)
        
        # Compute outputs
        threat_scores = self.threat_head(combined)
        role_probs = self.role_head(combined)
        
        # Global network embedding (mean pooling)
        network_embedding = self.network_head(combined.mean(dim=0, keepdim=True))
        
        # Edge coordination scores
        row, col = edge_index
        edge_features = torch.cat([combined[row], combined[col]], dim=-1)
        coordination_scores = self.edge_scorer(edge_features)
        
        return ThreatNetworkOutput(
            threat_scores=threat_scores,
            role_probabilities=role_probs,
            network_embedding=network_embedding,
            coordination_scores=coordination_scores,
            attention_weights=attention_weights
        )
    
    def get_critical_nodes(self, output: ThreatNetworkOutput, threshold: float = 0.7) -> List[int]:
        """
        Identify critical nodes in the threat network.
        
        Args:
            output: Model output
            threshold: Threat score threshold
            
        Returns:
            List of critical node indices
        """
        threat_scores = output.threat_scores.squeeze()
        critical_mask = threat_scores > threshold
        return torch.where(critical_mask)[0].tolist()
    
    def get_command_hierarchy(self, output: ThreatNetworkOutput) -> Dict:
        """
        Identify command hierarchy based on role predictions.
        
        Args:
            output: Model output
            
        Returns:
            Dictionary describing the command hierarchy
        """
        roles = output.role_probabilities.argmax(dim=-1)
        role_names = ['jammer', 'decoy', 'command', 'payload']
        
        hierarchy = {role: [] for role in role_names}
        
        for i, role_idx in enumerate(roles):
            hierarchy[role_names[role_idx]].append(i)
        
        return hierarchy


class ThreatNetworkLoss(nn.Module):
    """
    Combined loss function for threat network detection.
    
    Components:
        1. Threat classification loss (BCE)
        2. Role classification loss (CE)
        3. Coordination loss (contrastive)
        4. Network reconstruction loss (link prediction)
    """
    
    def __init__(
        self,
        threat_weight: float = 1.0,
        role_weight: float = 0.5,
        coordination_weight: float = 0.3,
        reconstruction_weight: float = 0.2
    ):
        super().__init__()
        self.threat_weight = threat_weight
        self.role_weight = role_weight
        self.coordination_weight = coordination_weight
        self.reconstruction_weight = reconstruction_weight
        
        self.bce_loss = nn.BCELoss()
        self.ce_loss = nn.CrossEntropyLoss()
        
    def forward(
        self,
        output: ThreatNetworkOutput,
        threat_labels: torch.Tensor,
        role_labels: torch.Tensor,
        coordination_labels: torch.Tensor
    ) -> Tuple[torch.Tensor, Dict[str, float]]:
        """
        Compute combined loss.
        
        Args:
            output: Model output
            threat_labels: Ground truth threat labels [N, 1]
            role_labels: Ground truth role labels [N]
            coordination_labels: Ground truth coordination labels [E, 1]
            
        Returns:
            Tuple of (total loss, loss components dict)
        """
        # Threat classification loss
        threat_loss = self.bce_loss(output.threat_scores, threat_labels)
        
        # Role classification loss
        role_loss = self.ce_loss(output.role_probabilities, role_labels)
        
        # Coordination loss
        coord_loss = self.bce_loss(output.coordination_scores, coordination_labels)
        
        # Total loss
        total_loss = (
            self.threat_weight * threat_loss +
            self.role_weight * role_loss +
            self.coordination_weight * coord_loss
        )
        
        loss_components = {
            'threat_loss': threat_loss.item(),
            'role_loss': role_loss.item(),
            'coordination_loss': coord_loss.item(),
            'total_loss': total_loss.item()
        }
        
        return total_loss, loss_components
