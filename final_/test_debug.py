import open3d as o3d
import numpy as np

# Load pcd
path = "/home/frinks123/Kapil/Work/Sandeep_dimention_defect_data/Khataniya/MV-DP3120-01P(02DA6319271) 1/MV-DP3120-01P(02DA6319271)/1/Image_Cloud_20260611_15_17_55_278.ply"
pcd = o3d.io.read_point_cloud(path)

# Filter
points = np.asarray(pcd.points)
z_max = max(points[:, 2])
z_min = z_max - 10
filtered_points = points[(points[:, 2] >= z_min) & (points[:, 2] <= z_max)]
filtered_pcd = o3d.geometry.PointCloud()
filtered_pcd.points = o3d.utility.Vector3dVector(filtered_points)

# Filter width
points_w = np.asarray(filtered_pcd.points)
filtered_points_w = points_w[(points_w[:, 0] >= -1) & (points_w[:, 0] <= 15)]
filtered_pcd_w = o3d.geometry.PointCloud()
filtered_pcd_w.points = o3d.utility.Vector3dVector(filtered_points_w)

# DBSCAN
labels = np.array(filtered_pcd_w.cluster_dbscan(eps=0.5, min_points=10, print_progress=False))
print(f"Total points: {len(pcd.points)}")
print(f"Filtered points: {len(filtered_pcd_w.points)}")
print(f"Labels range: 0 to {labels.max()}")

def fit_plane_to_pcd(pcd, distance_threshold=0.1, distances_min=0, distances_max=0):
    points = np.asarray(pcd.points)
    plane_model, inliers = pcd.segment_plane(distance_threshold=distance_threshold, ransac_n=3, num_iterations=1000)
    outlier_initial = pcd.select_by_index(inliers, invert=True)
    signed_distances = points[:, 0] * plane_model[0] + points[:, 1] * plane_model[1] + points[:, 2] * plane_model[2] + plane_model[3]
    signed_distance_mask = (signed_distances >= distances_min) & (signed_distances <= distances_max)
    filtered_points = points[signed_distance_mask]
    outliers_points = points[~signed_distance_mask]
    filtered_pcd = o3d.geometry.PointCloud()
    filtered_pcd.points = o3d.utility.Vector3dVector(filtered_points)
    outliers_pcd = o3d.geometry.PointCloud()
    outliers_pcd.points = o3d.utility.Vector3dVector(outliers_points)
    return plane_model, filtered_pcd, outliers_pcd, outlier_initial

def checking_normal_direction_of_plane(plane_model):
    normal = plane_model[0:3]
    normal = normal / np.linalg.norm(normal)
    cos_thetha = np.dot(normal, np.array([0, 0, 1]))
    thetha = np.arccos(cos_thetha)
    if thetha > np.deg2rad(10) and thetha < np.deg2rad(170):
        return False
    else:
        return True

distances_min = 0.3
distances_max = 2.0
plane_inlier_pcd = []

pts = np.asarray(filtered_pcd_w.points)
for cluster_index in range(labels.max() + 1):
    cluster_points = pts[labels == cluster_index]
    cluster_pcd = o3d.geometry.PointCloud()
    cluster_pcd.points = o3d.utility.Vector3dVector(cluster_points)

    if len(cluster_points) < 300:
        continue

    plane_model, inliers_pcd, outliers_pcd, outlier_initial_pcd = fit_plane_to_pcd(
        cluster_pcd, distances_min=distances_min, distances_max=distances_max
    )
    is_suitable_plane = checking_normal_direction_of_plane(plane_model)
    inliers_new = None
    if is_suitable_plane:
        pass
    else:
        plane_model, inliers_new, outliers_new, _ = fit_plane_to_pcd(
            outlier_initial_pcd, distances_min=distances_min, distances_max=distances_max
        )

    # Let's print sizes
    p_inliers = inliers_new if inliers_new else inliers_pcd
    print(f"Cluster {cluster_index}: points={len(cluster_points)}, is_suitable={is_suitable_plane}, inlier_pts={len(p_inliers.points)}")

    if inliers_new:
        if len(inliers_new.points) > 500:
            plane_inlier_pcd.append(inliers_new)
    else:
        if len(inliers_pcd.points) > 500:
            plane_inlier_pcd.append(inliers_pcd)

print(f"Final character count: {len(plane_inlier_pcd)}")
