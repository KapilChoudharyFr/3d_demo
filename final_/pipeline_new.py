import open3d as o3d
import numpy as np
from matplotlib import pyplot as plt
from utils import *

def preprocess_point_cloud(input_path):
    pcd = o3d.io.read_point_cloud(input_path)
    # o3d.visualization.draw_geometries([pcd])
    return pcd

def get_b_box(pcd):
    bbox = pcd.get_axis_aligned_bounding_box()
    bbox.color = (1, 0, 0)
    o3d.visualization.draw_geometries([pcd, bbox])
    return bbox

def det_z_range_from_pcd(pcd):
    points = np.asarray(pcd.points)
    z_max = max(points[:, 2])
    z_min = min(points[:, 2])
    return z_min, z_max

def filter_from_top_z(pcd, top_height=20):
    points = np.asarray(pcd.points)
    z_max = max(points[:, 2])
    z_min = z_max - top_height
    print("min_x ,max_x , min_y, max_y = ",min(points[:, 0]),max(points[:, 0]),min(points[:, 1]),max(points[:, 1]))
    filtered_points = points[(points[:, 2] >= z_min) & (points[:, 2] <= z_max)]
    filtered_pcd = o3d.geometry.PointCloud()
    filtered_pcd.points = o3d.utility.Vector3dVector(filtered_points)
    # o3d.visualization.draw_geometries([filtered_pcd])
    return filtered_pcd


def filter_points_in_width_range(pcd, width_range):
    points = np.asarray(pcd.points)
    filtered_points = points[(points[:, 0] >= width_range[0]) & (points[:, 0] <= width_range[1])]
    filtered_pcd = o3d.geometry.PointCloud()
    filtered_pcd.points = o3d.utility.Vector3dVector(filtered_points)
    # o3d.visualization.draw_geometries([filtered_pcd])
    return filtered_pcd

def dbscan_clustering(pcd, eps, min_points):
    labels = np.array(pcd.cluster_dbscan(eps=eps, min_points=min_points, print_progress=True))
    max_label = labels.max()
    print("point with label 0: ", np.where(labels == 0)[0])
    print("number of clusters = ", max_label + 1)
    # show all the cluster with different colors
    colors = plt.get_cmap("tab20")(labels / (max_label + 1))
    colors[labels < 0] = 0
    pcd.colors = o3d.utility.Vector3dVector(colors[:, :3])
    o3d.visualization.draw_geometries([pcd])
    return labels

def fit_plane_to_pcd(pcd, distance_threshold=0.05,distances_min=0,distances_max=0):
    points = np.asarray(pcd.points)
    # fit a plane to the points
    plane_model, inliers = pcd.segment_plane(distance_threshold=distance_threshold, ransac_n=3, num_iterations=1000)
    outlier_initial = pcd.select_by_index(inliers, invert=True)
    signed_distances = points[:, 0] * plane_model[0] + points[:, 1] * plane_model[1] + points[:, 2] * plane_model[2] + plane_model[3]
    signed_distance_mask = (signed_distances >= distances_min) & (signed_distances <= distances_max)
    filtered_points = points[signed_distance_mask]
    outliers_points = points[~signed_distance_mask]
    filtered_pcd = o3d.geometry.PointCloud()
    filtered_pcd.points = o3d.utility.Vector3dVector(filtered_points)
    # o3d.visualization.draw_geometries([filtered_pcd])
    outliers_pcd = o3d.geometry.PointCloud()
    outliers_pcd.points = o3d.utility.Vector3dVector(outliers_points)
    # o3d.visualization.draw_geometries([outliers_pcd])
    return plane_model, filtered_pcd, outliers_pcd, outlier_initial

def checking_normal_direction_of_plane(plane_model):
    normal = plane_model[0:3]
    normal = normal/np.linalg.norm(normal)
    # angle from vertical axis i.e., (0,0,1)
    cos_thetha = np.dot(normal, np.array([0,0,1]))
    thetha = np.arccos(cos_thetha)
    print("angle from vertical axis: ", np.rad2deg(thetha))
    # thetha can be in +-10 degree angles  and also it can be 180+-10 degree angles
    if thetha > np.deg2rad(10) and thetha <np.deg2rad(170):
        return False
    else:
        return True

# def selecting_z_plane(pcd,plane_model,inliers,outliers):
#     is_suitable_plane = checking_normal_direction_of_plane(plane_model)
#     if is_suitable_plane:
#         return inliers
#     else:
#         plane_model,inliers_new,outliers_new = fit_plane_to_pcd(outliers)
#         visualization_pcd([outliers],[0.8,0.8,0.8])
#         return outliers, plane_model, inliers_new, outliers_new

def visualization_pcd(list_of_pcds,colors=None):
    if colors:
        for pcd,color in zip(list_of_pcds,colors):
            pcd.paint_uniform_color(color)
    o3d.visualization.draw_geometries(list_of_pcds)

def points_section_based_on_multiple_plane_to_pcd_signed_distance(pcd_list, plane_model_list, distance_range_list):
    final_pcd_list = []
    # FOR EACH pcd in pcd_list
    for pcd, plane_model, distance_range in zip(pcd_list, plane_model_list, distance_range_list):
        # get the signed distance of each point to the plane
        points = np.asarray(pcd.points)
        signed_distance = points[:, 0] * plane_model[0] + points[:, 1] * plane_model[1] + points[:, 2] * plane_model[2] + plane_model[3]
        # filter the points based on the signed distance
        print("distance_range",distance_range[0],distance_range[1])
        filtered_points = points[(signed_distance >= distance_range[0]) & (signed_distance <= distance_range[1])]
        if len(filtered_points) < 200:
            continue
        filtered_pcd = o3d.geometry.PointCloud()
        filtered_pcd.points = o3d.utility.Vector3dVector(filtered_points)
        final_pcd_list.append(filtered_pcd)
        # o3d.visualization.draw_geometries([filtered_pcd])
        # plane_mesh_visualization(plane_model, filtered_pcd)
    # o3d.visualization.draw_geometries(final_pcd_list)
    return final_pcd_list

def list_of_signed_distances_n_copy(n, distance_range_min, distance_range_max):
    # repeate n times the distance range
    list_of_distances = []
    for i in range(n):
        list_of_distances.append((distance_range_min + i * (distance_range_max - distance_range_min) / n, distance_range_max + (i + 1) * (distance_range_max - distance_range_min) / n))
    return list_of_distances

def get_each_cluster_points(pcd, labels,distances_min=.2,distances_max=1):
    list_of_cluster_pcds = []
    list_of_plane_models = []

    plane_inlier_pcd = []
    points = np.asarray(pcd.points)
    for cluster_index in range(labels.max() + 1):
        cluster_points = points[labels == cluster_index]
        cluster_pcd = o3d.geometry.PointCloud()
        cluster_pcd.points = o3d.utility.Vector3dVector(cluster_points)
        # apply statistical outlier removal
        cl, ind = cluster_pcd.remove_statistical_outlier(20, 2)
        cluster_pcd = cluster_pcd.select_by_index(ind)

        if len(cluster_points) < 1000:
            continue

        # o3d.visualization.draw_geometries([cluster_pcd])
        list_of_cluster_pcds.append(cluster_pcd)
        plane_model, inliers_pcd, outliers_pcd, outlier_initial_pcd = fit_plane_to_pcd(cluster_pcd, distances_min=distances_min, distances_max=distances_max)
        is_suitable_plane = checking_normal_direction_of_plane(plane_model)
        inliers_new = None
        if is_suitable_plane:
            print("fitted is correct cluster_index")
            list_of_plane_models.append(plane_model)
            # o3d.visualization.draw_geometries([inliers_pcd],window_name="inliers_")

        else:
            print("fitted was wrong and now cleared")
            plane_model, inliers_new, outliers_new, _ = fit_plane_to_pcd(outlier_initial_pcd, distances_min=distances_min, distances_max=distances_max)
            list_of_plane_models.append(plane_model)
            # o3d.visualization.draw_geometries([inliers_new],window_name="inliers_new")
        
        if inliers_new:
            if len(inliers_new.points)>500:
                print("  new inliers point added from cluster_index",cluster_index)
                plane_inlier_pcd.append(inliers_new)
            else:
                print("plane is added")
                print("  But inliers are not added" )
                # remove the last element of the list_of_plane_models
                list_of_plane_models.pop()
                continue
        else:
            if len(inliers_pcd.points)>500:
                plane_inlier_pcd.append(inliers_pcd)
            else:
                print("plane is added")
                print("  But inliers are not added" )
                # remove the last element of the list_of_plane_models
                list_of_plane_models.pop()
                continue
        # plane_mesh_visualization(plane_model, cluster_pcd)
    return list_of_cluster_pcds, list_of_plane_models, plane_inlier_pcd

def remove_statistical_outlier_points(pcd_list,nb_neighbors=20, std_ratio=2):
    inlier_pcd_list = []
    for pcd in pcd_list:
        cl, ind = pcd.remove_statistical_outlier(nb_neighbors=nb_neighbors, std_ratio=std_ratio)
        print("number of outliers removed: ",len(ind))
        inlier_pcd = pcd.select_by_index(ind)

        inlier_pcd_list.append(inlier_pcd)
    return inlier_pcd_list

def get_bbox_character_heights(plane_model_list, inliers_pcd_list):
    list_of_character_heights = []
    for plane_model, inliers_pcd in zip(plane_model_list, inliers_pcd_list):
        points = np.asarray(inliers_pcd.points)
        signed_distance = points[:, 0] * plane_model[0] + points[:, 1] * plane_model[1] + points[:, 2] * plane_model[2] + plane_model[3]
        z_max = np.percentile(signed_distance,99.99)
        
        z_min = np.percentile(signed_distance,0.01)
        list_of_character_heights.append(z_max-z_min)
    return list_of_character_heights

def plane_mesh_visualization(plane_model, pcd=None, color=[0.0, 0.75, 1.0], default_size=10.0, visualize=True):
    """
    Creates a mathematically accurate plane mesh from a RANSAC plane model (A, B, C, D)
    and visualizes/returns it along with the point cloud at the correct location, orientation, and size.
    
    Parameters:
    -----------
    plane_model : list or np.ndarray of 4 elements (A, B, C, D)
        The plane equation coefficients: Ax + By + Cz + D = 0.
    pcd : o3d.geometry.PointCloud, optional
        The point cloud to visualize and use for sizing and centering the plane.
    color : list of 3 elements, optional
        The RGB color of the plane mesh (normalized to [0, 1]). Default is sleek cyan.
    default_size : float, optional
        The default size of the plane (width and height) if no point cloud is provided.
    visualize : bool, optional
        Whether to open the visualization window. Default is True.
        
    Returns:
    --------
    plane_mesh : o3d.geometry.TriangleMesh
        The generated plane mesh positioned at the correct 3D coordinates.
    """
    # 1. Normalize the plane normal and distance coefficient
    A, B, C, D = plane_model
    normal = np.array([A, B, C], dtype=float)
    norm = np.linalg.norm(normal)
    if norm < 1e-6:
        raise ValueError("Normal vector of the plane cannot be a zero vector.")
    
    n_unit = normal / norm
    d_coeff = D / norm  # So that n_unit . x + d_coeff = 0
    
    # 2. Build an orthonormal basis (u, v, n_unit)
    # Choose a reference vector not parallel to n_unit
    if abs(n_unit[0]) < 0.9:
        ref_vec = np.array([1.0, 0.0, 0.0])
    else:
        ref_vec = np.array([0.0, 1.0, 0.0])
        
    u = np.cross(ref_vec, n_unit)
    u = u / np.linalg.norm(u)
    v = np.cross(n_unit, u)  # n_unit, u, v form an orthonormal basis
    
    # Rotation matrix from standard XY-aligned box to the plane orientation
    # Column 0: u, Column 1: v, Column 2: n_unit
    R = np.column_stack((u, v, n_unit))
    
    # 3. Determine translation (centering) and sizing based on point cloud projection
    if pcd is not None and len(pcd.points) > 0:
        points = np.asarray(pcd.points)
        
        # Project points onto the plane's coordinate system (spanned by u and v)
        # Origin of plane coordinate system is -d_coeff * n_unit
        plane_origin = -d_coeff * n_unit
        
        # Shift points to plane origin
        shifted_points = points - plane_origin
        
        # Project onto u and v axes
        proj_x = np.dot(shifted_points, u)
        proj_y = np.dot(shifted_points, v)
        
        # Get min and max extents
        x_min, x_max = np.min(proj_x), np.max(proj_x)
        y_min, y_max = np.min(proj_y), np.max(proj_y)
        
        # Center of the bounding box in local plane coordinates
        x_center = (x_min + x_max) / 2.0
        y_center = (y_min + y_max) / 2.0
        
        # Dimensions of the bounding box
        width = x_max - x_min
        height = y_max - y_min
        
        # Prevent zero-size planes for degenerate/flat clouds
        width = max(width, 0.1)
        height = max(height, 0.1)
        
        # Add 15% padding for excellent visual presentation
        width_mesh = width * 1.15
        height_mesh = height * 1.15
        
        # Compute the absolute 3D position of the center
        center_3d = plane_origin + x_center * u + y_center * v
    else:
        # Default positioning if no point cloud is provided
        width_mesh = default_size
        height_mesh = default_size
        center_3d = -d_coeff * n_unit

    # Thickness (depth) of the plane box (adaptive to size)
    depth_mesh = max(width_mesh, height_mesh) * 0.005
    # Keep thickness within reasonable limits
    depth_mesh = np.clip(depth_mesh, 0.001, 0.1)
    
    # 4. Create and orient the plane mesh
    # We use a box so that it has volumetric presence and renders beautifully with shading
    plane_mesh = o3d.geometry.TriangleMesh.create_box(
        width=width_mesh, 
        height=height_mesh, 
        depth=depth_mesh
    )
    
    # Center the box mesh at (0, 0, 0)
    plane_mesh.translate([-width_mesh / 2.0, -height_mesh / 2.0, -depth_mesh / 2.0])
    
    # Rotate the box mesh to align its Z-normal with the plane normal
    plane_mesh.rotate(R, center=(0.0, 0.0, 0.0))
    
    # Translate the box mesh to its correct 3D location
    plane_mesh.translate(center_3d)
    
    # Color the mesh
    plane_mesh.paint_uniform_color(color)
    
    # Compute normals so that shading works properly and looks premium
    plane_mesh.compute_vertex_normals()
    
    if visualize:
        # 5. Visualize with point cloud
        geometries = [plane_mesh]
        if pcd is not None:
            geometries.append(pcd)
            
        vis = o3d.visualization.Visualizer()
        vis.create_window(window_name="Plane Mesh & Point Cloud Visualization", width=1280, height=720)
        
        for geom in geometries:
            vis.add_geometry(geom)
            
        opt = vis.get_render_option()
        opt.background_color = np.array([0.1, 0.1, 0.1])  # Sleek dark mode background
        opt.point_size = 3.0  # Crisp point rendering
        opt.show_coordinate_frame = True  # Adds engineering reference frame
        
        print(f"Visualizing plane: normal={n_unit}, center={center_3d}, dimensions={width_mesh:.3f}x{height_mesh:.3f}")
        vis.run()
        vis.destroy_window()
        
    return plane_mesh

def save_pcd_visualization_screen(list_of_pcds, save_path, width=1280, height=720, point_size=3.0, background_color=[0.1, 0.1, 0.1], interactive=True):
    """
    Visualizes a list of point clouds (or other geometries) and saves the screen image to a file.
    
    Parameters:
    -----------
    list_of_pcds : list of o3d.geometry.PointCloud or a single PointCloud
        The point cloud(s) or geometries to visualize.
    save_path : str
        The output image file path (e.g., 'screenshot.png').
    width : int, optional
        Width of the visualization window. Default is 1280.
    height : int, optional
        Height of the visualization window. Default is 720.
    point_size : float, optional
        Size of the rendered points. Default is 3.0.
    background_color : list of 3 floats, optional
        RGB background color (normalized to [0, 1]). Default is dark grey [0.1, 0.1, 0.1].
    interactive : bool, optional
        If True, opens the window for the user to interactively adjust the view/angle,
        and saves the screenshot of the final view when they close the window.
        If False, captures the default view immediately without opening an interactive window.
    """
    if not isinstance(list_of_pcds, list):
        list_of_pcds = [list_of_pcds]
        
    vis = o3d.visualization.Visualizer()
    
    # Try offscreen rendering if interactive is False
    try:
        vis.create_window(
            window_name="Saving Point Cloud Visualization", 
            width=width, 
            height=height, 
            visible=interactive
        )
    except Exception as e:
        print(f"Failed to create window with visible={interactive}, falling back to default window: {e}")
        vis.create_window(window_name="Saving Point Cloud Visualization", width=width, height=height)
        
    for geom in list_of_pcds:
        vis.add_geometry(geom)
        
    # Configure options for rich aesthetics
    opt = vis.get_render_option()
    opt.background_color = np.asarray(background_color)
    opt.point_size = point_size
    opt.show_coordinate_frame = False
    
    # Center and fit the view
    vis.reset_view_point(True)
    
    if interactive:
        print("-------------------------------------------------------------------------")
        print("Interactive Visualization Mode:")
        print("1. Rotate/zoom/pan the window to get the desired view angle.")
        print("2. Close the window when done, and the final view will be saved automatically.")
        print("-------------------------------------------------------------------------")
        vis.run()
    else:
        # Programmatic capture: need to let events process to draw the screen once
        vis.poll_events()
        vis.update_renderer()
        
    # Capture the image
    success = vis.capture_screen_image(save_path, do_render=True)
    vis.destroy_window()
    
    if success:
        print(f"[SUCCESS] Visualization screen successfully saved to: {save_path}")
    else:
        print(f"[ERROR] Failed to save visualization screen to: {save_path}")
    return success

        # pcd = preprocess_point_cloud(paths)
        # filtered_pcd = filter_from_top_z(pcd, top_height=10)
        # o3d.visualization.draw_geometries([filtered_pcd])
        # filtered_pcd = filter_points_in_width_range(filtered_pcd, width_range=[-15, 20])
        # o3d.visualization.draw_geometries([filtered_pcd])
        # labels = dbscan_clustering(filtered_pcd, eps=.2, min_points=10)
        # cluster_list, plane_model_list, plane_inlier_pcd_list = get_each_cluster_points(filtered_pcd, labels, distances_min=0.1, distances_max=1)
        # plane_inlier_pcd_list = remove_statistical_outlier_points(plane_inlier_pcd_list, nb_neighbors=40, std_ratio=2)
        # character_heights = get_bbox_character_heights(plane_model_list, plane_inlier_pcd_list)
        # # print("character_heights",character_heights)
        # save_pcd_visualization_screen(plane_inlier_pcd_list, save_path=f"Characters{i}.png", interactive=True)
