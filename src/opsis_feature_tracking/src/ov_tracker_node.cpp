// MP-01: run the OpenVINS feature tracker (FAST + KLT, or FAST + ORB) on live ROS 2 camera topics.
// Publishes an annotated image on /opsis/features/image and logs/CSVs tracking stats every second.
#include <chrono>
#include <cstdlib>
#include <fstream>
#include <memory>
#include <string>
#include <unordered_map>
#include <vector>

#include <Eigen/Dense>
#include <opencv2/core.hpp>

#include <cv_bridge/cv_bridge.hpp>
#include <message_filters/subscriber.h>
#include <message_filters/sync_policies/approximate_time.h>
#include <message_filters/synchronizer.h>
#include <rclcpp/rclcpp.hpp>
#include <sensor_msgs/msg/camera_info.hpp>
#include <sensor_msgs/msg/image.hpp>

#include "cam/CamRadtan.h"
#include "feat/Feature.h"
#include "feat/FeatureDatabase.h"
#include "track/TrackDescriptor.h"
#include "track/TrackKLT.h"
#include "utils/print.h"
#include "utils/sensor_data.h"

using ImageMsg = sensor_msgs::msg::Image;
using InfoMsg = sensor_msgs::msg::CameraInfo;
using SyncPolicy = message_filters::sync_policies::ApproximateTime<ImageMsg, ImageMsg>;
using Clock = std::chrono::steady_clock;

static std::string info_topic_for(const std::string &img_topic) {
  auto pos = img_topic.rfind('/');
  if (pos == std::string::npos) return "camera_info";
  return img_topic.substr(0, pos) + "/camera_info";
}

class OvTrackerNode : public rclcpp::Node {
public:
  OvTrackerNode() : Node("ov_tracker") {
    left_topic_ = declare_parameter<std::string>("left_topic", "/camera/left/image_raw");
    right_topic_ = declare_parameter<std::string>("right_topic", "");  // empty = mono
    std::string left_info = declare_parameter<std::string>("left_info_topic", "");
    std::string right_info = declare_parameter<std::string>("right_info_topic", "");
    tracker_type_ = declare_parameter<std::string>("tracker", "klt");  // klt | descriptor
    num_pts_ = declare_parameter<int>("num_pts", 200);
    fast_threshold_ = declare_parameter<int>("fast_threshold", 20);
    grid_x_ = declare_parameter<int>("grid_x", 5);
    grid_y_ = declare_parameter<int>("grid_y", 5);
    min_px_dist_ = declare_parameter<int>("min_px_dist", 10);
    histogram_ = declare_parameter<std::string>("histogram", "histogram");  // none | histogram | clahe
    knn_ratio_ = declare_parameter<double>("knn_ratio", 0.70);
    std::string csv = declare_parameter<std::string>("csv_path", "");

    ov_core::Printer::setPrintLevel("WARNING");
    stereo_ = !right_topic_.empty();
    if (left_info.empty()) left_info = info_topic_for(left_topic_);
    if (right_info.empty() && stereo_) right_info = info_topic_for(right_topic_);

    if (csv.empty()) {
      const char *home = std::getenv("HOME");
      csv = std::string(home ? home : ".") + "/ros2_ws/ov_tracking_stats_" + tracker_type_ + ".csv";
    }
    csv_.open(csv);
    csv_ << "wall_s,fps,proc_ms,active_feats,lost_per_frame,avg_track_len_frames\n";
    csv_path_ = csv;

    info_subs_.push_back(create_subscription<InfoMsg>(
        left_info, rclcpp::SensorDataQoS(), [this](InfoMsg::ConstSharedPtr m) { on_info(0, m); }));
    if (stereo_) {
      info_subs_.push_back(create_subscription<InfoMsg>(
          right_info, rclcpp::SensorDataQoS(), [this](InfoMsg::ConstSharedPtr m) { on_info(1, m); }));
      left_sub_.subscribe(this, left_topic_, rmw_qos_profile_sensor_data);
      right_sub_.subscribe(this, right_topic_, rmw_qos_profile_sensor_data);
      sync_ = std::make_shared<message_filters::Synchronizer<SyncPolicy>>(SyncPolicy(10), left_sub_, right_sub_);
      sync_->registerCallback(std::bind(&OvTrackerNode::on_stereo, this, std::placeholders::_1, std::placeholders::_2));
    } else {
      mono_sub_ = create_subscription<ImageMsg>(left_topic_, rclcpp::SensorDataQoS(),
                                                [this](ImageMsg::ConstSharedPtr m) { process({m}); });
    }
    pub_ = create_publisher<ImageMsg>("/opsis/features/image", 10);

    RCLCPP_INFO(get_logger(), "Tracker=%s  mode=%s  left=%s  right=%s", tracker_type_.c_str(),
                stereo_ ? "stereo" : "mono", left_topic_.c_str(), right_topic_.c_str());
    RCLCPP_INFO(get_logger(), "Waiting for camera_info on %s %s", left_info.c_str(), right_info.c_str());
    RCLCPP_INFO(get_logger(), "Stats CSV: %s", csv_path_.c_str());
    win_start_ = Clock::now();
  }

  ~OvTrackerNode() override {
    if (tot_frames_ > 0) {
      RCLCPP_INFO(get_logger(),
                  "SUMMARY [%s] frames=%ld  avg_proc=%.2f ms  avg_active=%.1f  lost/frame=%.2f  avg_track_len=%.1f frames",
                  tracker_type_.c_str(), tot_frames_, tot_proc_ms_ / tot_frames_, tot_active_ / tot_frames_,
                  tot_lost_ / tot_frames_, tot_lost_ > 0 ? tot_len_ / tot_lost_ : 0.0);
    }
  }

private:
  void on_info(size_t idx, InfoMsg::ConstSharedPtr m) {
    if (!info_[idx]) info_[idx] = m;
    if (tracker_) return;
    if (!info_[0] || (stereo_ && !info_[1])) return;
    init_tracker();
  }

  void init_tracker() {
    std::unordered_map<size_t, std::shared_ptr<ov_core::CamBase>> cams;
    for (size_t i = 0; i < (stereo_ ? 2u : 1u); ++i) {
      const auto &ci = *info_[i];
      double d[4] = {0, 0, 0, 0};
      for (size_t j = 0; j < 4 && j < ci.d.size(); ++j) d[j] = ci.d[j];
      Eigen::MatrixXd calib(8, 1);
      calib << ci.k[0], ci.k[4], ci.k[2], ci.k[5], d[0], d[1], d[2], d[3];
      auto cam = std::make_shared<ov_core::CamRadtan>((int)ci.width, (int)ci.height);
      cam->set_value(calib);
      cams.insert({i, cam});
      RCLCPP_INFO(get_logger(), "cam%zu %ux%u fx=%.1f fy=%.1f cx=%.1f cy=%.1f", i, ci.width, ci.height, ci.k[0],
                  ci.k[4], ci.k[2], ci.k[5]);
    }
    auto hist = ov_core::TrackBase::HistogramMethod::HISTOGRAM;
    if (histogram_ == "none") hist = ov_core::TrackBase::HistogramMethod::NONE;
    if (histogram_ == "clahe") hist = ov_core::TrackBase::HistogramMethod::CLAHE;

    if (tracker_type_ == "descriptor") {
      tracker_ = std::make_shared<ov_core::TrackDescriptor>(cams, num_pts_, 0, stereo_, hist, fast_threshold_, grid_x_,
                                                            grid_y_, min_px_dist_, knn_ratio_);
    } else {
      tracker_ = std::make_shared<ov_core::TrackKLT>(cams, num_pts_, 0, stereo_, hist, fast_threshold_, grid_x_,
                                                     grid_y_, min_px_dist_);
    }
    RCLCPP_INFO(get_logger(), "OpenVINS tracker ready. View: ros2 run rqt_image_view rqt_image_view /opsis/features/image");
  }

  void on_stereo(const ImageMsg::ConstSharedPtr &l, const ImageMsg::ConstSharedPtr &r) { process({l, r}); }

  void process(const std::vector<ImageMsg::ConstSharedPtr> &msgs) {
    if (!tracker_) {
      RCLCPP_INFO_THROTTLE(get_logger(), *get_clock(), 3000, "Images arriving, still waiting for camera_info...");
      return;
    }
    ov_core::CameraData data;
    data.timestamp = rclcpp::Time(msgs[0]->header.stamp).seconds();
    if (data.timestamp <= 0.0) data.timestamp = now().seconds();
    if (data.timestamp <= last_ts_) return;  // tracker needs strictly increasing time
    last_ts_ = data.timestamp;

    try {
      for (size_t i = 0; i < msgs.size(); ++i) {
        auto cv = cv_bridge::toCvShare(msgs[i], "mono8");
        data.sensor_ids.push_back((int)i);
        data.images.push_back(cv->image.clone());
        data.masks.push_back(cv::Mat::zeros(cv->image.rows, cv->image.cols, CV_8UC1));
      }
    } catch (const std::exception &e) {
      RCLCPP_WARN_THROTTLE(get_logger(), *get_clock(), 3000, "cv_bridge: %s", e.what());
      return;
    }

    auto t0 = Clock::now();
    tracker_->feed_new_camera(data);
    double proc_ms = std::chrono::duration<double, std::milli>(Clock::now() - t0).count();

    auto db = tracker_->get_feature_database();
    auto active = db->features_containing(data.timestamp, false, true);
    for (auto &f : active) age_[f->featid]++;
    auto lost = db->features_not_containing_newer(data.timestamp, false, true);
    for (auto &f : lost) {
      auto it = age_.find(f->featid);
      if (it != age_.end()) {
        w_len_ += it->second;
        tot_len_ += it->second;
        age_.erase(it);
      }
      f->to_delete = true;
    }
    db->cleanup();
    db->cleanup_measurements(data.timestamp - 2.0);  // bound memory

    w_frames_++; w_proc_ += proc_ms; w_active_ += active.size(); w_lost_ += lost.size();
    tot_frames_++; tot_proc_ms_ += proc_ms; tot_active_ += active.size(); tot_lost_ += lost.size();

    double wsec = std::chrono::duration<double>(Clock::now() - win_start_).count();
    if (wsec >= 1.0) {
      double fps = w_frames_ / wsec;
      double avg_len = w_lost_ > 0 ? w_len_ / w_lost_ : 0.0;
      last_overlay_ = cv::format("%s %.1ffps %.1fms feats=%.0f", tracker_type_.c_str(), fps, w_proc_ / w_frames_,
                                 w_active_ / w_frames_);
      RCLCPP_INFO(get_logger(), "fps=%.1f  proc=%.2f ms  active=%.0f  lost/frame=%.1f  avg_track_len=%.1f frames", fps,
                  w_proc_ / w_frames_, w_active_ / w_frames_, w_lost_ / w_frames_, avg_len);
      double wall = std::chrono::duration<double>(Clock::now().time_since_epoch()).count();
      csv_ << cv::format("%.3f,%.2f,%.3f,%.1f,%.2f,%.2f\n", wall, fps, w_proc_ / w_frames_, w_active_ / w_frames_,
                         w_lost_ / w_frames_, avg_len);
      csv_.flush();
      win_start_ = Clock::now();
      w_frames_ = 0; w_proc_ = w_active_ = w_lost_ = w_len_ = 0.0;
    }

    if (pub_->get_subscription_count() > 0) {
      cv::Mat out;
      tracker_->display_active(out, 255, 0, 0, 0, 0, 255, last_overlay_);
      pub_->publish(*cv_bridge::CvImage(msgs[0]->header, "bgr8", out).toImageMsg());
    }
  }

  // params
  std::string left_topic_, right_topic_, tracker_type_, histogram_, csv_path_;
  int num_pts_, fast_threshold_, grid_x_, grid_y_, min_px_dist_;
  double knn_ratio_;
  bool stereo_ = false;

  // ros
  std::vector<rclcpp::Subscription<InfoMsg>::SharedPtr> info_subs_;
  rclcpp::Subscription<ImageMsg>::SharedPtr mono_sub_;
  message_filters::Subscriber<ImageMsg> left_sub_, right_sub_;
  std::shared_ptr<message_filters::Synchronizer<SyncPolicy>> sync_;
  rclcpp::Publisher<ImageMsg>::SharedPtr pub_;
  InfoMsg::ConstSharedPtr info_[2];

  // tracker + stats
  std::shared_ptr<ov_core::TrackBase> tracker_;
  std::unordered_map<size_t, int> age_;
  double last_ts_ = -1.0;
  std::ofstream csv_;
  std::string last_overlay_;
  Clock::time_point win_start_;
  long w_frames_ = 0;
  double w_proc_ = 0, w_active_ = 0, w_lost_ = 0, w_len_ = 0;
  long tot_frames_ = 0;
  double tot_proc_ms_ = 0, tot_active_ = 0, tot_lost_ = 0, tot_len_ = 0;
};

int main(int argc, char **argv) {
  rclcpp::init(argc, argv);
  auto node = std::make_shared<OvTrackerNode>();
  rclcpp::spin(node);
  node.reset();  // print summary
  rclcpp::shutdown();
  return 0;
}
