#define WP_NO_BFLOAT16

#define WP_TILE_BLOCK_DIM 1
#define WP_NO_CRT
#include "builtin.h"
#include "deterministic.h"

#define builtin_tid1d() wp::tid(task_index, dim)
#define builtin_tid2d(x, y) wp::tid(x, y, task_index, dim)
#define builtin_tid3d(x, y, z) wp::tid(x, y, z, task_index, dim)
#define builtin_tid4d(x, y, z, w) wp::tid(x, y, z, w, task_index, dim)

#define builtin_block_dim() wp::block_dim()


// avoid namespacing of float type for casting to float type, this is to avoid wp::float(x), which is not valid in C++
#define float(x) cast_float(x)
#define adj_float(x, adj_x, adj_ret) adj_cast_float(x, adj_x, adj_ret)

#define int(x) cast_int(x)
#define adj_int(x, adj_x, adj_ret) adj_cast_int(x, adj_x, adj_ret)

struct wp_args_record_channels_bdf1681c {
    wp::array_t<wp::int32> clock;
    wp::array_t<wp::transform_t<wp::float32>> previous_body;
    wp::array_t<wp::vec_t<6, wp::float32>> legacy;
    wp::array_t<wp::vec_t<6, wp::float32>> corrected;
    wp::array_t<wp::transform_t<wp::float32>> previous_rows;
    wp::array_t<wp::vec_t<6, wp::float32>> legacy_rows;
    wp::array_t<wp::vec_t<6, wp::float32>> corrected_rows;
};


void record_channels_bdf1681c_cpu_kernel_forward(
    wp::launch_bounds_t<1> dim,
    size_t task_index,
    wp_args_record_channels_bdf1681c *_wp_args)
{
    //---------
    // argument vars
    wp::array_t<wp::int32> var_clock = _wp_args->clock;
    wp::array_t<wp::transform_t<wp::float32>> var_previous_body = _wp_args->previous_body;
    wp::array_t<wp::vec_t<6, wp::float32>> var_legacy = _wp_args->legacy;
    wp::array_t<wp::vec_t<6, wp::float32>> var_corrected = _wp_args->corrected;
    wp::array_t<wp::transform_t<wp::float32>> var_previous_rows = _wp_args->previous_rows;
    wp::array_t<wp::vec_t<6, wp::float32>> var_legacy_rows = _wp_args->legacy_rows;
    wp::array_t<wp::vec_t<6, wp::float32>> var_corrected_rows = _wp_args->corrected_rows;
    //---------
    // primal vars
#line 18 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 var_0;
#line 18 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    const wp::int32 var_1 = 0;
#line 18 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32* var_2;
#line 18 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 var_3;
#line 18 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 var_4;
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::transform_t<wp::float32>* var_5;
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::transform_t<wp::float32> var_6;
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<6, wp::float32>* var_7;
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<6, wp::float32> var_8;
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<6, wp::float32>* var_9;
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<6, wp::float32> var_10;
    //---------
    // forward
    // def record_channels(clock:wp.array[int],previous_body:wp.array[wp.transform],legacy:wp.array[wp.spatial_vector],corrected:wp.array[wp.spatial_vector],       <L 16>
    // body=wp.tid();row=clock[0]                                                             <L 18>
#line 18 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_0 = builtin_tid1d();
#line 18 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_2 = wp::address(var_clock, var_1);
#line 18 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_4 = wp::load(var_2);
#line 18 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_3 = wp::copy(var_4);
    // previous_rows[row,body]=previous_body[body];legacy_rows[row,body]=legacy[body];corrected_rows[row,body]=corrected[body]       <L 19>
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_5 = wp::address(var_previous_body, var_0);
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_6 = wp::load(var_5);
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::array_store(var_previous_rows, var_3, var_0, var_6);
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_7 = wp::address(var_legacy, var_0);
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_8 = wp::load(var_7);
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::array_store(var_legacy_rows, var_3, var_0, var_8);
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_9 = wp::address(var_corrected, var_0);
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_10 = wp::load(var_9);
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::array_store(var_corrected_rows, var_3, var_0, var_10);
}



void record_channels_bdf1681c_cpu_kernel_backward(
    wp::launch_bounds_t<1> dim,
    size_t task_index,
    wp_args_record_channels_bdf1681c *_wp_args,
    wp_args_record_channels_bdf1681c *_wp_adj_args)
{
    //---------
    // argument vars
    wp::array_t<wp::int32> var_clock = _wp_args->clock;
    wp::array_t<wp::transform_t<wp::float32>> var_previous_body = _wp_args->previous_body;
    wp::array_t<wp::vec_t<6, wp::float32>> var_legacy = _wp_args->legacy;
    wp::array_t<wp::vec_t<6, wp::float32>> var_corrected = _wp_args->corrected;
    wp::array_t<wp::transform_t<wp::float32>> var_previous_rows = _wp_args->previous_rows;
    wp::array_t<wp::vec_t<6, wp::float32>> var_legacy_rows = _wp_args->legacy_rows;
    wp::array_t<wp::vec_t<6, wp::float32>> var_corrected_rows = _wp_args->corrected_rows;
    wp::array_t<wp::int32> adj_clock = _wp_adj_args->clock;
    wp::array_t<wp::transform_t<wp::float32>> adj_previous_body = _wp_adj_args->previous_body;
    wp::array_t<wp::vec_t<6, wp::float32>> adj_legacy = _wp_adj_args->legacy;
    wp::array_t<wp::vec_t<6, wp::float32>> adj_corrected = _wp_adj_args->corrected;
    wp::array_t<wp::transform_t<wp::float32>> adj_previous_rows = _wp_adj_args->previous_rows;
    wp::array_t<wp::vec_t<6, wp::float32>> adj_legacy_rows = _wp_adj_args->legacy_rows;
    wp::array_t<wp::vec_t<6, wp::float32>> adj_corrected_rows = _wp_adj_args->corrected_rows;
    //---------
    // primal vars
#line 18 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 var_0;
#line 18 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    const wp::int32 var_1 = 0;
#line 18 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32* var_2;
#line 18 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 var_3;
#line 18 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 var_4;
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::transform_t<wp::float32>* var_5;
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::transform_t<wp::float32> var_6;
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<6, wp::float32>* var_7;
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<6, wp::float32> var_8;
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<6, wp::float32>* var_9;
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<6, wp::float32> var_10;
    //---------
    // dual vars
#line 18 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 adj_0 = {};
#line 18 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 adj_1 = {};
#line 18 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 adj_2 = {};
#line 18 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 adj_3 = {};
#line 18 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 adj_4 = {};
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::transform_t<wp::float32> adj_5 = {};
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::transform_t<wp::float32> adj_6 = {};
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<6, wp::float32> adj_7 = {};
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<6, wp::float32> adj_8 = {};
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<6, wp::float32> adj_9 = {};
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<6, wp::float32> adj_10 = {};
    //---------
    // forward
    // def record_channels(clock:wp.array[int],previous_body:wp.array[wp.transform],legacy:wp.array[wp.spatial_vector],corrected:wp.array[wp.spatial_vector],       <L 16>
    // body=wp.tid();row=clock[0]                                                             <L 18>
#line 18 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_0 = builtin_tid1d();
#line 18 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_2 = wp::address(var_clock, var_1);
#line 18 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_4 = wp::load(var_2);
#line 18 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_3 = wp::copy(var_4);
    // previous_rows[row,body]=previous_body[body];legacy_rows[row,body]=legacy[body];corrected_rows[row,body]=corrected[body]       <L 19>
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_5 = wp::address(var_previous_body, var_0);
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_6 = wp::load(var_5);
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    // wp::array_store(var_previous_rows, var_3, var_0, var_6);
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_7 = wp::address(var_legacy, var_0);
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_8 = wp::load(var_7);
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    // wp::array_store(var_legacy_rows, var_3, var_0, var_8);
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_9 = wp::address(var_corrected, var_0);
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_10 = wp::load(var_9);
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    // wp::array_store(var_corrected_rows, var_3, var_0, var_10);
    //---------
    // reverse
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_array_store(var_corrected_rows, var_3, var_0, var_10, adj_corrected_rows, adj_3, adj_0, adj_9);
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_address(var_corrected, var_0, adj_corrected, adj_0, adj_9);
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_array_store(var_legacy_rows, var_3, var_0, var_8, adj_legacy_rows, adj_3, adj_0, adj_7);
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_address(var_legacy, var_0, adj_legacy, adj_0, adj_7);
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_array_store(var_previous_rows, var_3, var_0, var_6, adj_previous_rows, adj_3, adj_0, adj_5);
#line 19 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_address(var_previous_body, var_0, adj_previous_body, adj_0, adj_5);
    // adj: previous_rows[row,body]=previous_body[body];legacy_rows[row,body]=legacy[body];corrected_rows[row,body]=corrected[body]  <L 19>
#line 18 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_copy(var_4, adj_2, adj_3);
#line 18 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_address(var_clock, var_1, adj_clock, adj_1, adj_2);
    // adj: body=wp.tid();row=clock[0]                                                        <L 18>
    // adj: def record_channels(clock:wp.array[int],previous_body:wp.array[wp.transform],legacy:wp.array[wp.spatial_vector],corrected:wp.array[wp.spatial_vector],  <L 16>
    return;
}



extern "C" {

// Python CPU entry points
WP_API void record_channels_bdf1681c_cpu_forward(
    wp::launch_bounds_t<1> *dim,
    wp_args_record_channels_bdf1681c *_wp_args)
{
    wp::tile_shared_storage_t tile_mem;
#if defined(WP_ENABLE_TILES_IN_STACK_MEMORY)
    wp::shared_tile_storage = &tile_mem;
#endif

    for (size_t task_index = 0; task_index < dim->size; ++task_index)
    {
        record_channels_bdf1681c_cpu_kernel_forward(*dim, task_index, _wp_args);
    }
}

} // extern C



extern "C" {

WP_API void record_channels_bdf1681c_cpu_backward(
    wp::launch_bounds_t<1> *dim,
    wp_args_record_channels_bdf1681c *_wp_args,
    wp_args_record_channels_bdf1681c *_wp_adj_args)
{
    wp::tile_shared_storage_t tile_mem;
#if defined(WP_ENABLE_TILES_IN_STACK_MEMORY)
    wp::shared_tile_storage = &tile_mem;
#endif

    for (size_t task_index = 0; task_index < dim->size; ++task_index)
    {
        record_channels_bdf1681c_cpu_kernel_backward(*dim, task_index, _wp_args, _wp_adj_args);
    }
}

} // extern C

struct wp_args_record_notify_d3ec42c1 {
    wp::array_t<wp::int32> clock;
    wp::array_t<wp::transform_t<wp::float32>> before_pose;
    wp::array_t<wp::transform_t<wp::float32>> after_pose;
    wp::array_t<wp::vec_t<6, wp::float32>> before_velocity;
    wp::array_t<wp::vec_t<6, wp::float32>> after_velocity;
    wp::array_t<wp::transform_t<wp::float32>> before_pose_rows;
    wp::array_t<wp::transform_t<wp::float32>> after_pose_rows;
    wp::array_t<wp::vec_t<6, wp::float32>> before_velocity_rows;
    wp::array_t<wp::vec_t<6, wp::float32>> after_velocity_rows;
};


void record_notify_d3ec42c1_cpu_kernel_forward(
    wp::launch_bounds_t<1> dim,
    size_t task_index,
    wp_args_record_notify_d3ec42c1 *_wp_args)
{
    //---------
    // argument vars
    wp::array_t<wp::int32> var_clock = _wp_args->clock;
    wp::array_t<wp::transform_t<wp::float32>> var_before_pose = _wp_args->before_pose;
    wp::array_t<wp::transform_t<wp::float32>> var_after_pose = _wp_args->after_pose;
    wp::array_t<wp::vec_t<6, wp::float32>> var_before_velocity = _wp_args->before_velocity;
    wp::array_t<wp::vec_t<6, wp::float32>> var_after_velocity = _wp_args->after_velocity;
    wp::array_t<wp::transform_t<wp::float32>> var_before_pose_rows = _wp_args->before_pose_rows;
    wp::array_t<wp::transform_t<wp::float32>> var_after_pose_rows = _wp_args->after_pose_rows;
    wp::array_t<wp::vec_t<6, wp::float32>> var_before_velocity_rows = _wp_args->before_velocity_rows;
    wp::array_t<wp::vec_t<6, wp::float32>> var_after_velocity_rows = _wp_args->after_velocity_rows;
    //---------
    // primal vars
#line 10 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 var_0;
#line 10 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    const wp::int32 var_1 = 0;
#line 10 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32* var_2;
#line 10 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 var_3;
#line 10 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 var_4;
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::transform_t<wp::float32>* var_5;
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::transform_t<wp::float32> var_6;
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::transform_t<wp::float32>* var_7;
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::transform_t<wp::float32> var_8;
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<6, wp::float32>* var_9;
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<6, wp::float32> var_10;
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<6, wp::float32>* var_11;
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<6, wp::float32> var_12;
    //---------
    // forward
    // def record_notify(clock:wp.array[int],before_pose:wp.array[wp.transform],after_pose:wp.array[wp.transform],       <L 6>
    // body=wp.tid();row=clock[0]                                                             <L 10>
#line 10 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_0 = builtin_tid1d();
#line 10 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_2 = wp::address(var_clock, var_1);
#line 10 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_4 = wp::load(var_2);
#line 10 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_3 = wp::copy(var_4);
    // before_pose_rows[row,body]=before_pose[body];after_pose_rows[row,body]=after_pose[body]       <L 11>
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_5 = wp::address(var_before_pose, var_0);
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_6 = wp::load(var_5);
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::array_store(var_before_pose_rows, var_3, var_0, var_6);
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_7 = wp::address(var_after_pose, var_0);
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_8 = wp::load(var_7);
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::array_store(var_after_pose_rows, var_3, var_0, var_8);
    // before_velocity_rows[row,body]=before_velocity[body];after_velocity_rows[row,body]=after_velocity[body]       <L 12>
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_9 = wp::address(var_before_velocity, var_0);
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_10 = wp::load(var_9);
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::array_store(var_before_velocity_rows, var_3, var_0, var_10);
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_11 = wp::address(var_after_velocity, var_0);
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_12 = wp::load(var_11);
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::array_store(var_after_velocity_rows, var_3, var_0, var_12);
}



void record_notify_d3ec42c1_cpu_kernel_backward(
    wp::launch_bounds_t<1> dim,
    size_t task_index,
    wp_args_record_notify_d3ec42c1 *_wp_args,
    wp_args_record_notify_d3ec42c1 *_wp_adj_args)
{
    //---------
    // argument vars
    wp::array_t<wp::int32> var_clock = _wp_args->clock;
    wp::array_t<wp::transform_t<wp::float32>> var_before_pose = _wp_args->before_pose;
    wp::array_t<wp::transform_t<wp::float32>> var_after_pose = _wp_args->after_pose;
    wp::array_t<wp::vec_t<6, wp::float32>> var_before_velocity = _wp_args->before_velocity;
    wp::array_t<wp::vec_t<6, wp::float32>> var_after_velocity = _wp_args->after_velocity;
    wp::array_t<wp::transform_t<wp::float32>> var_before_pose_rows = _wp_args->before_pose_rows;
    wp::array_t<wp::transform_t<wp::float32>> var_after_pose_rows = _wp_args->after_pose_rows;
    wp::array_t<wp::vec_t<6, wp::float32>> var_before_velocity_rows = _wp_args->before_velocity_rows;
    wp::array_t<wp::vec_t<6, wp::float32>> var_after_velocity_rows = _wp_args->after_velocity_rows;
    wp::array_t<wp::int32> adj_clock = _wp_adj_args->clock;
    wp::array_t<wp::transform_t<wp::float32>> adj_before_pose = _wp_adj_args->before_pose;
    wp::array_t<wp::transform_t<wp::float32>> adj_after_pose = _wp_adj_args->after_pose;
    wp::array_t<wp::vec_t<6, wp::float32>> adj_before_velocity = _wp_adj_args->before_velocity;
    wp::array_t<wp::vec_t<6, wp::float32>> adj_after_velocity = _wp_adj_args->after_velocity;
    wp::array_t<wp::transform_t<wp::float32>> adj_before_pose_rows = _wp_adj_args->before_pose_rows;
    wp::array_t<wp::transform_t<wp::float32>> adj_after_pose_rows = _wp_adj_args->after_pose_rows;
    wp::array_t<wp::vec_t<6, wp::float32>> adj_before_velocity_rows = _wp_adj_args->before_velocity_rows;
    wp::array_t<wp::vec_t<6, wp::float32>> adj_after_velocity_rows = _wp_adj_args->after_velocity_rows;
    //---------
    // primal vars
#line 10 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 var_0;
#line 10 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    const wp::int32 var_1 = 0;
#line 10 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32* var_2;
#line 10 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 var_3;
#line 10 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 var_4;
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::transform_t<wp::float32>* var_5;
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::transform_t<wp::float32> var_6;
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::transform_t<wp::float32>* var_7;
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::transform_t<wp::float32> var_8;
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<6, wp::float32>* var_9;
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<6, wp::float32> var_10;
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<6, wp::float32>* var_11;
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<6, wp::float32> var_12;
    //---------
    // dual vars
#line 10 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 adj_0 = {};
#line 10 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 adj_1 = {};
#line 10 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 adj_2 = {};
#line 10 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 adj_3 = {};
#line 10 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 adj_4 = {};
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::transform_t<wp::float32> adj_5 = {};
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::transform_t<wp::float32> adj_6 = {};
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::transform_t<wp::float32> adj_7 = {};
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::transform_t<wp::float32> adj_8 = {};
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<6, wp::float32> adj_9 = {};
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<6, wp::float32> adj_10 = {};
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<6, wp::float32> adj_11 = {};
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<6, wp::float32> adj_12 = {};
    //---------
    // forward
    // def record_notify(clock:wp.array[int],before_pose:wp.array[wp.transform],after_pose:wp.array[wp.transform],       <L 6>
    // body=wp.tid();row=clock[0]                                                             <L 10>
#line 10 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_0 = builtin_tid1d();
#line 10 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_2 = wp::address(var_clock, var_1);
#line 10 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_4 = wp::load(var_2);
#line 10 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_3 = wp::copy(var_4);
    // before_pose_rows[row,body]=before_pose[body];after_pose_rows[row,body]=after_pose[body]       <L 11>
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_5 = wp::address(var_before_pose, var_0);
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_6 = wp::load(var_5);
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    // wp::array_store(var_before_pose_rows, var_3, var_0, var_6);
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_7 = wp::address(var_after_pose, var_0);
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_8 = wp::load(var_7);
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    // wp::array_store(var_after_pose_rows, var_3, var_0, var_8);
    // before_velocity_rows[row,body]=before_velocity[body];after_velocity_rows[row,body]=after_velocity[body]       <L 12>
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_9 = wp::address(var_before_velocity, var_0);
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_10 = wp::load(var_9);
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    // wp::array_store(var_before_velocity_rows, var_3, var_0, var_10);
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_11 = wp::address(var_after_velocity, var_0);
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_12 = wp::load(var_11);
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    // wp::array_store(var_after_velocity_rows, var_3, var_0, var_12);
    //---------
    // reverse
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_array_store(var_after_velocity_rows, var_3, var_0, var_12, adj_after_velocity_rows, adj_3, adj_0, adj_11);
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_address(var_after_velocity, var_0, adj_after_velocity, adj_0, adj_11);
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_array_store(var_before_velocity_rows, var_3, var_0, var_10, adj_before_velocity_rows, adj_3, adj_0, adj_9);
#line 12 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_address(var_before_velocity, var_0, adj_before_velocity, adj_0, adj_9);
    // adj: before_velocity_rows[row,body]=before_velocity[body];after_velocity_rows[row,body]=after_velocity[body]  <L 12>
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_array_store(var_after_pose_rows, var_3, var_0, var_8, adj_after_pose_rows, adj_3, adj_0, adj_7);
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_address(var_after_pose, var_0, adj_after_pose, adj_0, adj_7);
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_array_store(var_before_pose_rows, var_3, var_0, var_6, adj_before_pose_rows, adj_3, adj_0, adj_5);
#line 11 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_address(var_before_pose, var_0, adj_before_pose, adj_0, adj_5);
    // adj: before_pose_rows[row,body]=before_pose[body];after_pose_rows[row,body]=after_pose[body]  <L 11>
#line 10 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_copy(var_4, adj_2, adj_3);
#line 10 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_address(var_clock, var_1, adj_clock, adj_1, adj_2);
    // adj: body=wp.tid();row=clock[0]                                                        <L 10>
    // adj: def record_notify(clock:wp.array[int],before_pose:wp.array[wp.transform],after_pose:wp.array[wp.transform],  <L 6>
    return;
}



extern "C" {

// Python CPU entry points
WP_API void record_notify_d3ec42c1_cpu_forward(
    wp::launch_bounds_t<1> *dim,
    wp_args_record_notify_d3ec42c1 *_wp_args)
{
    wp::tile_shared_storage_t tile_mem;
#if defined(WP_ENABLE_TILES_IN_STACK_MEMORY)
    wp::shared_tile_storage = &tile_mem;
#endif

    for (size_t task_index = 0; task_index < dim->size; ++task_index)
    {
        record_notify_d3ec42c1_cpu_kernel_forward(*dim, task_index, _wp_args);
    }
}

} // extern C



extern "C" {

WP_API void record_notify_d3ec42c1_cpu_backward(
    wp::launch_bounds_t<1> *dim,
    wp_args_record_notify_d3ec42c1 *_wp_args,
    wp_args_record_notify_d3ec42c1 *_wp_adj_args)
{
    wp::tile_shared_storage_t tile_mem;
#if defined(WP_ENABLE_TILES_IN_STACK_MEMORY)
    wp::shared_tile_storage = &tile_mem;
#endif

    for (size_t task_index = 0; task_index < dim->size; ++task_index)
    {
        record_notify_d3ec42c1_cpu_kernel_backward(*dim, task_index, _wp_args, _wp_adj_args);
    }
}

} // extern C

struct wp_args_record_contacts_e45d2245 {
    wp::array_t<wp::int32> clock;
    wp::array_t<wp::int32> count;
    wp::array_t<wp::vec_t<3, wp::int32>> indices;
    wp::array_t<wp::vec_t<3, wp::float32>> bary;
    wp::array_t<wp::int32> shape;
    wp::array_t<wp::vec_t<3, wp::float32>> body_pos;
    wp::array_t<wp::vec_t<3, wp::float32>> body_vel;
    wp::array_t<wp::vec_t<3, wp::float32>> normal;
    wp::array_t<wp::float32> penalty;
    wp::array_t<wp::float32> kd;
    wp::array_t<wp::float32> mu;
    wp::array_t<wp::int32> counts;
    wp::array_t<wp::vec_t<3, wp::int32>> index_rows;
    wp::array_t<wp::vec_t<3, wp::float32>> bary_rows;
    wp::array_t<wp::int32> shape_rows;
    wp::array_t<wp::vec_t<3, wp::float32>> pos_rows;
    wp::array_t<wp::vec_t<3, wp::float32>> vel_rows;
    wp::array_t<wp::vec_t<3, wp::float32>> normal_rows;
    wp::array_t<wp::float32> penalty_rows;
    wp::array_t<wp::float32> kd_rows;
    wp::array_t<wp::float32> mu_rows;
};


void record_contacts_e45d2245_cpu_kernel_forward(
    wp::launch_bounds_t<1> dim,
    size_t task_index,
    wp_args_record_contacts_e45d2245 *_wp_args)
{
    //---------
    // argument vars
    wp::array_t<wp::int32> var_clock = _wp_args->clock;
    wp::array_t<wp::int32> var_count = _wp_args->count;
    wp::array_t<wp::vec_t<3, wp::int32>> var_indices = _wp_args->indices;
    wp::array_t<wp::vec_t<3, wp::float32>> var_bary = _wp_args->bary;
    wp::array_t<wp::int32> var_shape = _wp_args->shape;
    wp::array_t<wp::vec_t<3, wp::float32>> var_body_pos = _wp_args->body_pos;
    wp::array_t<wp::vec_t<3, wp::float32>> var_body_vel = _wp_args->body_vel;
    wp::array_t<wp::vec_t<3, wp::float32>> var_normal = _wp_args->normal;
    wp::array_t<wp::float32> var_penalty = _wp_args->penalty;
    wp::array_t<wp::float32> var_kd = _wp_args->kd;
    wp::array_t<wp::float32> var_mu = _wp_args->mu;
    wp::array_t<wp::int32> var_counts = _wp_args->counts;
    wp::array_t<wp::vec_t<3, wp::int32>> var_index_rows = _wp_args->index_rows;
    wp::array_t<wp::vec_t<3, wp::float32>> var_bary_rows = _wp_args->bary_rows;
    wp::array_t<wp::int32> var_shape_rows = _wp_args->shape_rows;
    wp::array_t<wp::vec_t<3, wp::float32>> var_pos_rows = _wp_args->pos_rows;
    wp::array_t<wp::vec_t<3, wp::float32>> var_vel_rows = _wp_args->vel_rows;
    wp::array_t<wp::vec_t<3, wp::float32>> var_normal_rows = _wp_args->normal_rows;
    wp::array_t<wp::float32> var_penalty_rows = _wp_args->penalty_rows;
    wp::array_t<wp::float32> var_kd_rows = _wp_args->kd_rows;
    wp::array_t<wp::float32> var_mu_rows = _wp_args->mu_rows;
    //---------
    // primal vars
#line 29 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 var_0;
#line 29 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    const wp::int32 var_1 = 0;
#line 29 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32* var_2;
#line 29 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 var_3;
#line 29 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 var_4;
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    const wp::int32 var_5 = 0;
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    bool var_6;
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    const wp::int32 var_7 = 0;
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32* var_8;
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 var_9;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    bool var_10;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    const wp::int32 var_11 = 0;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32* var_12;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    bool var_13;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 var_14;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::shape_t* var_15;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    const wp::int32 var_16 = 1;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 var_17;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::shape_t var_18;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    bool var_19;
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::int32>* var_20;
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::int32> var_21;
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::float32>* var_22;
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::float32> var_23;
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32* var_24;
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 var_25;
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::float32>* var_26;
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::float32> var_27;
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::float32>* var_28;
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::float32> var_29;
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::float32>* var_30;
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::float32> var_31;
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::float32* var_32;
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::float32 var_33;
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::float32* var_34;
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::float32 var_35;
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::float32* var_36;
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::float32 var_37;
    //---------
    // forward
    // def record_contacts(clock:wp.array[int],count:wp.array[int],indices:wp.array[wp.vec3i],bary:wp.array[wp.vec3],shape:wp.array[int],       <L 23>
    // contact=wp.tid();row=clock[0]                                                          <L 29>
#line 29 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_0 = builtin_tid1d();
#line 29 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_2 = wp::address(var_clock, var_1);
#line 29 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_4 = wp::load(var_2);
#line 29 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_3 = wp::copy(var_4);
    // if contact==0:counts[row]=count[0]                                                     <L 30>
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_6 = (var_0 == var_5);
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    if (var_6) {
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
        var_8 = wp::address(var_count, var_7);
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
        var_9 = wp::load(var_8);
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
        wp::array_store(var_counts, var_3, var_9);
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    }
    // if contact>=count[0] or contact>=shape_rows.shape[1]:return                            <L 31>
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_12 = wp::address(var_count, var_11);
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_14 = wp::load(var_12);
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_13 = (var_0 >= var_14);
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_10 = var_13;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    if (!var_10) {
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
        var_15 = &(var_shape_rows.shape);
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
        var_18 = wp::load(var_15);
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
        var_17 = wp::extract(var_18, var_16);
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
        var_19 = (var_0 >= var_17);
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
        var_10 = var_10 || var_19;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    }
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    if (var_10) {
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
        return;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    }
    // index_rows[row,contact]=indices[contact];bary_rows[row,contact]=bary[contact];shape_rows[row,contact]=shape[contact]       <L 32>
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_20 = wp::address(var_indices, var_0);
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_21 = wp::load(var_20);
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::array_store(var_index_rows, var_3, var_0, var_21);
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_22 = wp::address(var_bary, var_0);
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_23 = wp::load(var_22);
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::array_store(var_bary_rows, var_3, var_0, var_23);
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_24 = wp::address(var_shape, var_0);
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_25 = wp::load(var_24);
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::array_store(var_shape_rows, var_3, var_0, var_25);
    // pos_rows[row,contact]=body_pos[contact];vel_rows[row,contact]=body_vel[contact];normal_rows[row,contact]=normal[contact]       <L 33>
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_26 = wp::address(var_body_pos, var_0);
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_27 = wp::load(var_26);
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::array_store(var_pos_rows, var_3, var_0, var_27);
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_28 = wp::address(var_body_vel, var_0);
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_29 = wp::load(var_28);
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::array_store(var_vel_rows, var_3, var_0, var_29);
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_30 = wp::address(var_normal, var_0);
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_31 = wp::load(var_30);
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::array_store(var_normal_rows, var_3, var_0, var_31);
    // penalty_rows[row,contact]=penalty[contact];kd_rows[row,contact]=kd[contact];mu_rows[row,contact]=mu[contact]       <L 34>
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_32 = wp::address(var_penalty, var_0);
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_33 = wp::load(var_32);
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::array_store(var_penalty_rows, var_3, var_0, var_33);
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_34 = wp::address(var_kd, var_0);
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_35 = wp::load(var_34);
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::array_store(var_kd_rows, var_3, var_0, var_35);
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_36 = wp::address(var_mu, var_0);
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_37 = wp::load(var_36);
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::array_store(var_mu_rows, var_3, var_0, var_37);
}



void record_contacts_e45d2245_cpu_kernel_backward(
    wp::launch_bounds_t<1> dim,
    size_t task_index,
    wp_args_record_contacts_e45d2245 *_wp_args,
    wp_args_record_contacts_e45d2245 *_wp_adj_args)
{
    //---------
    // argument vars
    wp::array_t<wp::int32> var_clock = _wp_args->clock;
    wp::array_t<wp::int32> var_count = _wp_args->count;
    wp::array_t<wp::vec_t<3, wp::int32>> var_indices = _wp_args->indices;
    wp::array_t<wp::vec_t<3, wp::float32>> var_bary = _wp_args->bary;
    wp::array_t<wp::int32> var_shape = _wp_args->shape;
    wp::array_t<wp::vec_t<3, wp::float32>> var_body_pos = _wp_args->body_pos;
    wp::array_t<wp::vec_t<3, wp::float32>> var_body_vel = _wp_args->body_vel;
    wp::array_t<wp::vec_t<3, wp::float32>> var_normal = _wp_args->normal;
    wp::array_t<wp::float32> var_penalty = _wp_args->penalty;
    wp::array_t<wp::float32> var_kd = _wp_args->kd;
    wp::array_t<wp::float32> var_mu = _wp_args->mu;
    wp::array_t<wp::int32> var_counts = _wp_args->counts;
    wp::array_t<wp::vec_t<3, wp::int32>> var_index_rows = _wp_args->index_rows;
    wp::array_t<wp::vec_t<3, wp::float32>> var_bary_rows = _wp_args->bary_rows;
    wp::array_t<wp::int32> var_shape_rows = _wp_args->shape_rows;
    wp::array_t<wp::vec_t<3, wp::float32>> var_pos_rows = _wp_args->pos_rows;
    wp::array_t<wp::vec_t<3, wp::float32>> var_vel_rows = _wp_args->vel_rows;
    wp::array_t<wp::vec_t<3, wp::float32>> var_normal_rows = _wp_args->normal_rows;
    wp::array_t<wp::float32> var_penalty_rows = _wp_args->penalty_rows;
    wp::array_t<wp::float32> var_kd_rows = _wp_args->kd_rows;
    wp::array_t<wp::float32> var_mu_rows = _wp_args->mu_rows;
    wp::array_t<wp::int32> adj_clock = _wp_adj_args->clock;
    wp::array_t<wp::int32> adj_count = _wp_adj_args->count;
    wp::array_t<wp::vec_t<3, wp::int32>> adj_indices = _wp_adj_args->indices;
    wp::array_t<wp::vec_t<3, wp::float32>> adj_bary = _wp_adj_args->bary;
    wp::array_t<wp::int32> adj_shape = _wp_adj_args->shape;
    wp::array_t<wp::vec_t<3, wp::float32>> adj_body_pos = _wp_adj_args->body_pos;
    wp::array_t<wp::vec_t<3, wp::float32>> adj_body_vel = _wp_adj_args->body_vel;
    wp::array_t<wp::vec_t<3, wp::float32>> adj_normal = _wp_adj_args->normal;
    wp::array_t<wp::float32> adj_penalty = _wp_adj_args->penalty;
    wp::array_t<wp::float32> adj_kd = _wp_adj_args->kd;
    wp::array_t<wp::float32> adj_mu = _wp_adj_args->mu;
    wp::array_t<wp::int32> adj_counts = _wp_adj_args->counts;
    wp::array_t<wp::vec_t<3, wp::int32>> adj_index_rows = _wp_adj_args->index_rows;
    wp::array_t<wp::vec_t<3, wp::float32>> adj_bary_rows = _wp_adj_args->bary_rows;
    wp::array_t<wp::int32> adj_shape_rows = _wp_adj_args->shape_rows;
    wp::array_t<wp::vec_t<3, wp::float32>> adj_pos_rows = _wp_adj_args->pos_rows;
    wp::array_t<wp::vec_t<3, wp::float32>> adj_vel_rows = _wp_adj_args->vel_rows;
    wp::array_t<wp::vec_t<3, wp::float32>> adj_normal_rows = _wp_adj_args->normal_rows;
    wp::array_t<wp::float32> adj_penalty_rows = _wp_adj_args->penalty_rows;
    wp::array_t<wp::float32> adj_kd_rows = _wp_adj_args->kd_rows;
    wp::array_t<wp::float32> adj_mu_rows = _wp_adj_args->mu_rows;
    //---------
    // primal vars
#line 29 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 var_0;
#line 29 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    const wp::int32 var_1 = 0;
#line 29 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32* var_2;
#line 29 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 var_3;
#line 29 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 var_4;
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    const wp::int32 var_5 = 0;
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    bool var_6;
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    const wp::int32 var_7 = 0;
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32* var_8;
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 var_9;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    bool var_10;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    const wp::int32 var_11 = 0;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32* var_12;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    bool var_13;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 var_14;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::shape_t* var_15;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    const wp::int32 var_16 = 1;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 var_17;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::shape_t var_18;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    bool var_19;
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::int32>* var_20;
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::int32> var_21;
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::float32>* var_22;
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::float32> var_23;
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32* var_24;
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 var_25;
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::float32>* var_26;
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::float32> var_27;
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::float32>* var_28;
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::float32> var_29;
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::float32>* var_30;
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::float32> var_31;
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::float32* var_32;
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::float32 var_33;
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::float32* var_34;
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::float32 var_35;
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::float32* var_36;
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::float32 var_37;
    //---------
    // dual vars
#line 29 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 adj_0 = {};
#line 29 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 adj_1 = {};
#line 29 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 adj_2 = {};
#line 29 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 adj_3 = {};
#line 29 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 adj_4 = {};
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 adj_5 = {};
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    bool adj_6 = {};
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 adj_7 = {};
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 adj_8 = {};
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 adj_9 = {};
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    bool adj_10 = {};
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 adj_11 = {};
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 adj_12 = {};
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    bool adj_13 = {};
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 adj_14 = {};
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::shape_t adj_15 = {};
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 adj_16 = {};
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 adj_17 = {};
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::shape_t adj_18 = {};
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    bool adj_19 = {};
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::int32> adj_20 = {};
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::int32> adj_21 = {};
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::float32> adj_22 = {};
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::float32> adj_23 = {};
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 adj_24 = {};
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::int32 adj_25 = {};
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::float32> adj_26 = {};
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::float32> adj_27 = {};
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::float32> adj_28 = {};
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::float32> adj_29 = {};
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::float32> adj_30 = {};
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::vec_t<3, wp::float32> adj_31 = {};
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::float32 adj_32 = {};
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::float32 adj_33 = {};
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::float32 adj_34 = {};
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::float32 adj_35 = {};
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::float32 adj_36 = {};
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::float32 adj_37 = {};
    //---------
    // forward
    // def record_contacts(clock:wp.array[int],count:wp.array[int],indices:wp.array[wp.vec3i],bary:wp.array[wp.vec3],shape:wp.array[int],       <L 23>
    // contact=wp.tid();row=clock[0]                                                          <L 29>
#line 29 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_0 = builtin_tid1d();
#line 29 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_2 = wp::address(var_clock, var_1);
#line 29 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_4 = wp::load(var_2);
#line 29 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_3 = wp::copy(var_4);
    // if contact==0:counts[row]=count[0]                                                     <L 30>
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_6 = (var_0 == var_5);
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    if (var_6) {
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
        var_8 = wp::address(var_count, var_7);
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
        var_9 = wp::load(var_8);
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
        // wp::array_store(var_counts, var_3, var_9);
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    }
    // if contact>=count[0] or contact>=shape_rows.shape[1]:return                            <L 31>
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_12 = wp::address(var_count, var_11);
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_14 = wp::load(var_12);
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_13 = (var_0 >= var_14);
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_10 = var_13;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    if (!var_10) {
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
        var_15 = &(var_shape_rows.shape);
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
        var_18 = wp::load(var_15);
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
        var_17 = wp::extract(var_18, var_16);
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
        var_19 = (var_0 >= var_17);
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
        var_10 = var_10 || var_19;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    }
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    if (var_10) {
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
        goto label0;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    }
    // index_rows[row,contact]=indices[contact];bary_rows[row,contact]=bary[contact];shape_rows[row,contact]=shape[contact]       <L 32>
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_20 = wp::address(var_indices, var_0);
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_21 = wp::load(var_20);
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    // wp::array_store(var_index_rows, var_3, var_0, var_21);
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_22 = wp::address(var_bary, var_0);
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_23 = wp::load(var_22);
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    // wp::array_store(var_bary_rows, var_3, var_0, var_23);
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_24 = wp::address(var_shape, var_0);
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_25 = wp::load(var_24);
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    // wp::array_store(var_shape_rows, var_3, var_0, var_25);
    // pos_rows[row,contact]=body_pos[contact];vel_rows[row,contact]=body_vel[contact];normal_rows[row,contact]=normal[contact]       <L 33>
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_26 = wp::address(var_body_pos, var_0);
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_27 = wp::load(var_26);
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    // wp::array_store(var_pos_rows, var_3, var_0, var_27);
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_28 = wp::address(var_body_vel, var_0);
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_29 = wp::load(var_28);
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    // wp::array_store(var_vel_rows, var_3, var_0, var_29);
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_30 = wp::address(var_normal, var_0);
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_31 = wp::load(var_30);
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    // wp::array_store(var_normal_rows, var_3, var_0, var_31);
    // penalty_rows[row,contact]=penalty[contact];kd_rows[row,contact]=kd[contact];mu_rows[row,contact]=mu[contact]       <L 34>
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_32 = wp::address(var_penalty, var_0);
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_33 = wp::load(var_32);
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    // wp::array_store(var_penalty_rows, var_3, var_0, var_33);
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_34 = wp::address(var_kd, var_0);
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_35 = wp::load(var_34);
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    // wp::array_store(var_kd_rows, var_3, var_0, var_35);
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_36 = wp::address(var_mu, var_0);
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    var_37 = wp::load(var_36);
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    // wp::array_store(var_mu_rows, var_3, var_0, var_37);
    //---------
    // reverse
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_array_store(var_mu_rows, var_3, var_0, var_37, adj_mu_rows, adj_3, adj_0, adj_36);
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_address(var_mu, var_0, adj_mu, adj_0, adj_36);
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_array_store(var_kd_rows, var_3, var_0, var_35, adj_kd_rows, adj_3, adj_0, adj_34);
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_address(var_kd, var_0, adj_kd, adj_0, adj_34);
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_array_store(var_penalty_rows, var_3, var_0, var_33, adj_penalty_rows, adj_3, adj_0, adj_32);
#line 34 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_address(var_penalty, var_0, adj_penalty, adj_0, adj_32);
    // adj: penalty_rows[row,contact]=penalty[contact];kd_rows[row,contact]=kd[contact];mu_rows[row,contact]=mu[contact]  <L 34>
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_array_store(var_normal_rows, var_3, var_0, var_31, adj_normal_rows, adj_3, adj_0, adj_30);
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_address(var_normal, var_0, adj_normal, adj_0, adj_30);
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_array_store(var_vel_rows, var_3, var_0, var_29, adj_vel_rows, adj_3, adj_0, adj_28);
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_address(var_body_vel, var_0, adj_body_vel, adj_0, adj_28);
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_array_store(var_pos_rows, var_3, var_0, var_27, adj_pos_rows, adj_3, adj_0, adj_26);
#line 33 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_address(var_body_pos, var_0, adj_body_pos, adj_0, adj_26);
    // adj: pos_rows[row,contact]=body_pos[contact];vel_rows[row,contact]=body_vel[contact];normal_rows[row,contact]=normal[contact]  <L 33>
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_array_store(var_shape_rows, var_3, var_0, var_25, adj_shape_rows, adj_3, adj_0, adj_24);
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_address(var_shape, var_0, adj_shape, adj_0, adj_24);
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_array_store(var_bary_rows, var_3, var_0, var_23, adj_bary_rows, adj_3, adj_0, adj_22);
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_address(var_bary, var_0, adj_bary, adj_0, adj_22);
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_array_store(var_index_rows, var_3, var_0, var_21, adj_index_rows, adj_3, adj_0, adj_20);
#line 32 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_address(var_indices, var_0, adj_indices, adj_0, adj_20);
    // adj: index_rows[row,contact]=indices[contact];bary_rows[row,contact]=bary[contact];shape_rows[row,contact]=shape[contact]  <L 32>
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    if (var_10) {
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
        label0:;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    }
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    if (!var_10) {
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
        adj_shape_rows.shape = adj_15;
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    }
#line 31 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_address(var_count, var_11, adj_count, adj_11, adj_12);
    // adj: if contact>=count[0] or contact>=shape_rows.shape[1]:return                       <L 31>
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    if (var_6) {
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
        wp::adj_array_store(var_counts, var_3, var_9, adj_counts, adj_3, adj_8);
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
        wp::adj_address(var_count, var_7, adj_count, adj_7, adj_8);
#line 30 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    }
    // adj: if contact==0:counts[row]=count[0]                                                <L 30>
#line 29 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_copy(var_4, adj_2, adj_3);
#line 29 "/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim/labenv/contact_force_acquisition_kernels_v1.py"
    wp::adj_address(var_clock, var_1, adj_clock, adj_1, adj_2);
    // adj: contact=wp.tid();row=clock[0]                                                     <L 29>
    // adj: def record_contacts(clock:wp.array[int],count:wp.array[int],indices:wp.array[wp.vec3i],bary:wp.array[wp.vec3],shape:wp.array[int],  <L 23>
    return;
}



extern "C" {

// Python CPU entry points
WP_API void record_contacts_e45d2245_cpu_forward(
    wp::launch_bounds_t<1> *dim,
    wp_args_record_contacts_e45d2245 *_wp_args)
{
    wp::tile_shared_storage_t tile_mem;
#if defined(WP_ENABLE_TILES_IN_STACK_MEMORY)
    wp::shared_tile_storage = &tile_mem;
#endif

    for (size_t task_index = 0; task_index < dim->size; ++task_index)
    {
        record_contacts_e45d2245_cpu_kernel_forward(*dim, task_index, _wp_args);
    }
}

} // extern C



extern "C" {

WP_API void record_contacts_e45d2245_cpu_backward(
    wp::launch_bounds_t<1> *dim,
    wp_args_record_contacts_e45d2245 *_wp_args,
    wp_args_record_contacts_e45d2245 *_wp_adj_args)
{
    wp::tile_shared_storage_t tile_mem;
#if defined(WP_ENABLE_TILES_IN_STACK_MEMORY)
    wp::shared_tile_storage = &tile_mem;
#endif

    for (size_t task_index = 0; task_index < dim->size; ++task_index)
    {
        record_contacts_e45d2245_cpu_kernel_backward(*dim, task_index, _wp_args, _wp_adj_args);
    }
}

} // extern C

