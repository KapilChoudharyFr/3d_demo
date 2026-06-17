import numpy as np
import open3d as o3d


def compute_surface_variation(pcd: o3d.geometry.PointCloud, k: int = 30):
    points = np.asarray(pcd.points)
    kdtree = o3d.geometry.KDTreeFlann(pcd)
    surface_variation = np.zeros(len(points))
    for i in range(len(points)):
        k, idx, _ = kdtree.search_knn_vector_3d(points[i], k + 1)

        neighbors = points[np.asarray(idx)]

        cov = np.cov(neighbors.T)

        eigvals = np.linalg.eigvalsh(cov)

        surface_variation[i] = eigvals[0] / np.sum(eigvals)

    return surface_variation

def visualize_surface_variation(pcd: o3d.geometry.PointCloud, surface_variation: np.ndarray):
    var_norm = (surface_variation - surface_variation.min()) / (
        surface_variation.max() - surface_variation.min()
        )
    points = np.asarray(pcd.points)
    colors = np.zeros((len(points), 3))
    colors[:, 0] = var_norm  # red
    colors[:, 2] = 1 - var_norm  # blue
    rough_indices = get_rough_point_indices(surface_variation)
    rough_pcd = pcd.select_by_index(rough_indices)
    o3d.visualization.draw_geometries([rough_pcd])

def get_rough_point_indices(surface_variation: np.ndarray, threshold: float = 0.1):
    print("min,max,mean,median",min(surface_variation),max(surface_variation),np.mean(surface_variation),np.median(surface_variation))
    return np.where(surface_variation < threshold)[0]

    

# def visualize_pcd_array(pcds: list[o3d.geometry.PointCloud], color=(0, 1, 0)):
#     """
#     Visualization of multiple point clouds.
    
#     Args:
#         pcds (list[o3d.geometry.PointCloud]): List of point clouds to visualize.
#         color (tuple): Color of the point clouds in RGB format.
#     """
#     for pcd in pcds:
#         pcd.paint_uniform_color(color)
#     o3d.visualization.draw_geometries(pcds)



def check_roughness_and_select_points(pcd: o3d.geometry.PointCloud, k: int = 20, threshold: float = 0.1):
    """
    Checks the roughness of each point in a point cloud using KNN local surface variation.
    
    Args:
        pcd (o3d.geometry.PointCloud): Input point cloud.
        k (int): Number of nearest neighbors to consider.
        threshold (float): Threshold for maximum neighbor distance. Points with any neighbor
                           farther than this threshold are considered rough/outliers.
    
    Returns:
        tuple: (rough_indices, smooth_indices), where each is a numpy array of point indices.
        If all points are smooth, rough_indices will be empty.
    """
    if not isinstance(pcd, o3d.geometry.PointCloud):
        raise TypeError("pcd must be an open3d.geometry.PointCloud object.")
    if pcd.has_points() is False:
        return np.array([], dtype=np.int32), np.array([], dtype=np.int32)

    points = np.asarray(pcd.points)
    if points.shape[0] < k:
        return np.array([], dtype=np.int32), np.arange(points.shape[0], dtype=np.int32)

    # Build KDTree for efficient neighbor search
    kdtree = o3d.geometry.KDTreeFlann(pcd)

    n_points = points.shape[0]
    rough_indices = []
    smooth_indices = []

    for i in range(n_points):
        # Find k-nearest neighbors
        k, indices, distances = kdtree.search_knn_vector_3d(points[i], k + 1)
        
        # Remove the point itself (first neighbor)
        neighbor_distances = np.asarray(distances)[1:]
        
        # Check if any neighbor is too far (indicating roughness/outlier)
        if np.any(neighbor_distances > threshold):
            rough_indices.append(i)
        else:
            smooth_indices.append(i)

    return np.array(rough_indices, dtype=np.int32), np.array(smooth_indices, dtype=np.int32)


def check_roughness_and_select_points_original_logic(pcd: o3d.geometry.PointCloud, k: int = 30):
    """
    Recreates the original logic from the provided snippet which uses a different definition of roughness.
    This version checks the maximum distance among the k-nearest neighbors.
    
    Args:
        pcd (o3d.geometry.PointCloud): Input point cloud.
        k (int): Number of nearest neighbors to consider.
    
    Returns:
        tuple: (rough_indices, smooth_indices, character) where rough_indices are the indices of 
               points considered rough, smooth_indices are the indices of smooth points, 
               and character is the original point cloud with colors set.
    """
    if not isinstance(pcd, o3d.geometry.PointCloud):
        raise TypeError("pcd must be an open3d.geometry.PointCloud object.")
    if pcd.has_points() is False:
        return np.array([], dtype=np.int32), np.array([], dtype=np.int32), pcd

    # Initialize colors: 0.7 for all points (default)
    colors = np.zeros((len(pcd.points), 3))
    colors[:] = [0.7, 0.7, 0.7]
    
    # Build KDTree for efficient neighbor search
    kdtree = o3d.geometry.KDTreeFlann(pcd)
    points = np.asarray(pcd.points)
    
    rough_indices = []
    smooth_indices = []
    
    # Threshold: 0.100
    # The original code uses max(z) - min(z) > 0.1 as a filter condition, but it's applied to neighbors' z-values.
    # It then checks if ANY neighbor distance > 0.1.
    # However, the provided snippet doesn't use the max(z) - min(z) check to color points, 
    # only neighbor distances.
    
    for i in range(len(points)):
        # Find k-nearest neighbors
        k_count, indices, distances = kdtree.search_knn_vector_3d(points[i], k)
        
        # Remove the point itself (first neighbor)
        neighbor_indices = np.asarray(indices)[1:]
        neighbor_distances = np.asarray(distances)[1:]
        
        # Check for roughness based on the original logic
        # The original code calculates max(z) - min(z) for neighbors but doesn't seem to use 
        # it directly for coloring in the same loop iteration. It primarily uses the distance check.
        # We will implement the distance check as it's the one directly coloring.
        
        # Check if any neighbor distance is > 0.1
        if np.any(neighbor_distances > 0.1):
            colors[neighbor_indices] = [1, 0, 0]  # Mark as red (rough)
            rough_indices.append(i)
        else:
            smooth_indices.append(i)
            
    # Apply colors to the point cloud
    pcd.colors = o3d.utility.Vector3dVector(colors)
    
    return rough_indices, smooth_indices, pcd
