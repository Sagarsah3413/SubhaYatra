import { useEffect, useState } from "react";
import axios from "axios";
import { useNavigate } from "react-router-dom";
import UserStatsCard from "../../components/UserStatsCard";
import { API_URL as API } from "../../config/api";
import ProvidersModeration from './ProvidersModeration';

export default function AdminDashboard() {
  const navigate = useNavigate();
  const [lastLoginTime, setLastLoginTime] = useState(null);
  const [lastLogoutTime, setLastLogoutTime] = useState(null);
  const [submittedPlaces, setSubmittedPlaces] = useState([]);
  const [submittedHotels, setSubmittedHotels] = useState([]);
  const [submittedRestaurants, setSubmittedRestaurants] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('overview');
  const [selectedPlace, setSelectedPlace] = useState(null);
  const [selectedHotel, setSelectedHotel] = useState(null);
  const [selectedRestaurant, setSelectedRestaurant] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [filterType, setFilterType] = useState('all');
  const [submissionTypeFilter, setSubmissionTypeFilter] = useState('all'); // all, place, hotel, restaurant
  const [stats, setStats] = useState({
    totalPlaces: 0,
    totalHotels: 0,
    totalRestaurants: 0,
    recentSubmissions: 0
  });
  const [reviews, setReviews] = useState([]);
  const [reviewStats, setReviewStats] = useState({
    total_reviews: 0,
    pending_reviews: 0,
    approved_reviews: 0,
    rejected_reviews: 0,
    average_rating: 0
  });
  const [selectedReview, setSelectedReview] = useState(null);

  // Users tab state
  const [users, setUsers] = useState([]);
  const [usersLoading, setUsersLoading] = useState(false);
  const [selectedUser, setSelectedUser] = useState(null);
  const [userSearch, setUserSearch] = useState('');

  // Search history tab state
  const [searchHistory, setSearchHistory] = useState([]);
  const [searchHistoryLoading, setSearchHistoryLoading] = useState(false);
  const [searchHistoryFilter, setSearchHistoryFilter] = useState('');

  const getAuthHeaders = () => {
    const adminData = localStorage.getItem("admin");
    if (!adminData) {
      navigate("/admin/login");
      return null;
    }
    
    try {
      const admin = JSON.parse(adminData);
      if (!admin.access_token) {
        navigate("/admin/login");
        return null;
      }
      
      return {
        headers: {
          'Authorization': `Bearer ${admin.access_token}`
        }
      };
    } catch (err) {
      console.error("Failed to parse admin data:", err);
      navigate("/admin/login");
      return null;
    }
  };

  const fetchUsers = async () => {
    const auth = getAuthHeaders();
    if (!auth) return;
    setUsersLoading(true);
    try {
      const res = await axios.get(
        `${API}/api/admin/users?limit=100`,
        auth
      );
      setUsers(res.data.users || []);
    } catch (err) {
      console.error("Failed to fetch users:", err);
    } finally {
      setUsersLoading(false);
    }
  };

  const fetchSearchHistory = async (filter = '') => {
    const auth = getAuthHeaders();
    if (!auth) return;
    setSearchHistoryLoading(true);
    try {
      const res = await axios.get(
        `${API}/api/admin/search-history?limit=200&search=${encodeURIComponent(filter)}`,
        auth
      );
      setSearchHistory(res.data || []);
    } catch (err) {
      console.error('Failed to fetch search history:', err);
    } finally {
      setSearchHistoryLoading(false);
    }
  };

  // Fetch submitted places, hotels, and restaurants (user submissions only) - load on mount for stats
  useEffect(() => {
    const fetchSubmittedData = async () => {
      setLoading(true);
      try {
        // Fetch all places including pending ones for admin
        const placesRes = await axios.get(`${API}/api/places?limit=1000&status=all`);
        // Filter to only show user submissions (not dataset places)
        const userSubmissions = (placesRes.data.places || []).filter(place => place.source === 'user_submission');
        setSubmittedPlaces(userSubmissions);

        // Fetch all hotels and filter for user submissions
        const hotelsRes = await axios.get(`${API}/api/hotels?limit=1000`);
        const userHotels = (hotelsRes.data.hotels || []).filter(hotel => hotel.source === 'user_submission');
        setSubmittedHotels(userHotels);

        // Fetch all restaurants and filter for user submissions
        const restaurantsRes = await axios.get(`${API}/api/restaurants?limit=1000`);
        const userRestaurants = (restaurantsRes.data.restaurants || []).filter(restaurant => restaurant.source === 'user_submission');
        setSubmittedRestaurants(userRestaurants);

      } catch (err) {
        console.error("Failed to fetch submitted data:", err);
      } finally {
        setLoading(false);
      }
    };
    
    fetchSubmittedData();
  }, []);

  // Fetch stats (for hotels and restaurants only - places stats come from submittedPlaces)
  useEffect(() => {
    const fetchStats = async () => {
      try {
        const [hotelsRes, restaurantsRes] = await Promise.all([
          axios.get(`${API}/api/hotels?limit=1`),
          axios.get(`${API}/api/restaurants?limit=1`)
        ]);
        
        setStats({
          totalPlaces: 0, // Will be calculated from submittedPlaces
          totalHotels: hotelsRes.data.total || 0,
          totalRestaurants: restaurantsRes.data.total || 0,
          recentSubmissions: 0 // Will be calculated from all submissions
        });
      } catch (err) {
        console.error("Failed to fetch stats:", err);
      }
    };
    fetchStats();
  }, [submittedPlaces, submittedHotels, submittedRestaurants]);

  // Fetch last login/logout times
  useEffect(() => {
    const fetchAdminActivity = async () => {
      try {
        const res = await axios.get(`${API}/api/admin/sessions`, getAuthHeaders());
        setLastLoginTime(res.data?.[0]?.login_at ? new Date(res.data[0].login_at).toLocaleString() : null);
        setLastLogoutTime(res.data?.[0]?.logout_at ? new Date(res.data[0].logout_at).toLocaleString() : null);
      } catch (err) {
        console.error("Failed to fetch admin activity:", err);
      }
    };
    fetchAdminActivity();
  }, []);

  // Fetch reviews
  useEffect(() => {
    const fetchReviews = async () => {
      try {
        const res = await axios.get(`${API}/api/reviews?status=pending&limit=100`);
        setReviews(res.data.reviews || []);
      } catch (err) {
        console.error("Failed to fetch reviews:", err);
      }
    };
    fetchReviews();
  }, []);

  // Fetch review stats
  useEffect(() => {
    const fetchReviewStats = async () => {
      try {
        const res = await axios.get(`${API}/api/admin/dashboard`, getAuthHeaders());
        const d = res.data;
        setReviewStats({
          total_reviews:    d.review_stats?.total    ?? 0,
          pending_reviews:  d.review_stats?.pending  ?? d.pending?.reviews ?? 0,
          approved_reviews: d.review_stats?.approved ?? 0,
          rejected_reviews: d.review_stats?.rejected ?? 0,
          average_rating:   d.review_stats?.avg_rating ?? 0,
        });
      } catch (err) {
        console.error("Failed to fetch review stats:", err);
      }
    };
    fetchReviewStats();
  }, []);

  // Filter places
  const filteredPlaces = submittedPlaces.filter(place => {
    const matchesSearch = place.name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
                         place.location?.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesType = filterType === 'all' || place.type === filterType;
    return matchesSearch && matchesType;
  });

  // Delete place handler
  const handleDeletePlace = async (placeId) => {
    if (!window.confirm("Are you sure you want to delete this place?")) return;
    
    try {
      await axios.delete(`${API}/api/places/${placeId}`, getAuthHeaders());
      setSubmittedPlaces(prev => prev.filter(p => p.id !== placeId));
      setSelectedPlace(null);
      
      // Show success toast
      showToast('success', 'Place deleted successfully!');
    } catch (err) {
      console.error("Failed to delete place:", err);
      showToast('error', 'Failed to delete place. Please try again.');
    }
  };

  // Approve place handler
  const handleApprovePlace = async (placeId) => {
    try {
      await axios.post(`${API}/api/places/${placeId}/approve`, {}, getAuthHeaders());
      setSubmittedPlaces(prev => prev.map(p => 
        p.id === placeId ? { ...p, status: 'approved' } : p
      ));
      if (selectedPlace?.id === placeId) {
        setSelectedPlace({ ...selectedPlace, status: 'approved' });
      }
      showToast('success', 'Place approved successfully!');
    } catch (err) {
      console.error("Failed to approve place:", err);
      showToast('error', 'Failed to approve place. Please try again.');
    }
  };

  // Reject place handler
  const handleRejectPlace = async (placeId) => {
    if (!window.confirm("Are you sure you want to reject this place?")) return;
    
    try {
      await axios.post(`${API}/api/places/${placeId}/reject`, {}, getAuthHeaders());
      setSubmittedPlaces(prev => prev.map(p => 
        p.id === placeId ? { ...p, status: 'rejected' } : p
      ));
      if (selectedPlace?.id === placeId) {
        setSelectedPlace({ ...selectedPlace, status: 'rejected' });
      }
      showToast('success', 'Place rejected successfully!');
    } catch (err) {
      console.error("Failed to reject place:", err);
      showToast('error', 'Failed to reject place. Please try again.');
    }
  };

  // Hotel handlers
  const handleApproveHotel = async (hotelId) => {
    try {
      await axios.post(`${API}/api/hotels/${hotelId}/approve`, {}, getAuthHeaders());
      setSubmittedHotels(prev => prev.map(h => 
        h.id === hotelId ? { ...h, status: 'approved' } : h
      ));
      if (selectedHotel?.id === hotelId) {
        setSelectedHotel({ ...selectedHotel, status: 'approved' });
      }
      showToast('success', 'Hotel approved successfully!');
    } catch (err) {
      console.error("Failed to approve hotel:", err);
      showToast('error', 'Failed to approve hotel. Please try again.');
    }
  };

  const handleRejectHotel = async (hotelId) => {
    if (!window.confirm("Are you sure you want to reject this hotel?")) return;
    
    try {
      await axios.post(`${API}/api/hotels/${hotelId}/reject`, {}, getAuthHeaders());
      setSubmittedHotels(prev => prev.map(h => 
        h.id === hotelId ? { ...h, status: 'rejected' } : h
      ));
      if (selectedHotel?.id === hotelId) {
        setSelectedHotel({ ...selectedHotel, status: 'rejected' });
      }
      showToast('success', 'Hotel rejected successfully!');
    } catch (err) {
      console.error("Failed to reject hotel:", err);
      showToast('error', 'Failed to reject hotel. Please try again.');
    }
  };

  const handleDeleteHotel = async (hotelId) => {
    if (!window.confirm("Are you sure you want to delete this hotel?")) return;
    
    try {
      await axios.delete(`${API}/api/hotels/${hotelId}`, getAuthHeaders());
      setSubmittedHotels(prev => prev.filter(h => h.id !== hotelId));
      setSelectedHotel(null);
      showToast('success', 'Hotel deleted successfully!');
    } catch (err) {
      console.error("Failed to delete hotel:", err);
      showToast('error', 'Failed to delete hotel. Please try again.');
    }
  };

  // Restaurant handlers
  const handleApproveRestaurant = async (restaurantId) => {
    try {
      await axios.post(`${API}/api/restaurants/${restaurantId}/approve`, {}, getAuthHeaders());
      setSubmittedRestaurants(prev => prev.map(r => 
        r.id === restaurantId ? { ...r, status: 'approved' } : r
      ));
      if (selectedRestaurant?.id === restaurantId) {
        setSelectedRestaurant({ ...selectedRestaurant, status: 'approved' });
      }
      showToast('success', 'Restaurant approved successfully!');
    } catch (err) {
      console.error("Failed to approve restaurant:", err);
      showToast('error', 'Failed to approve restaurant. Please try again.');
    }
  };

  const handleRejectRestaurant = async (restaurantId) => {
    if (!window.confirm("Are you sure you want to reject this restaurant?")) return;
    
    try {
      await axios.post(`${API}/api/restaurants/${restaurantId}/reject`, {}, getAuthHeaders());
      setSubmittedRestaurants(prev => prev.map(r => 
        r.id === restaurantId ? { ...r, status: 'rejected' } : r
      ));
      if (selectedRestaurant?.id === restaurantId) {
        setSelectedRestaurant({ ...selectedRestaurant, status: 'rejected' });
      }
      showToast('success', 'Restaurant rejected successfully!');
    } catch (err) {
      console.error("Failed to reject restaurant:", err);
      showToast('error', 'Failed to reject restaurant. Please try again.');
    }
  };

  const handleDeleteRestaurant = async (restaurantId) => {
    if (!window.confirm("Are you sure you want to delete this restaurant?")) return;
    
    try {
      await axios.delete(`${API}/api/restaurants/${restaurantId}`, getAuthHeaders());
      setSubmittedRestaurants(prev => prev.filter(r => r.id !== restaurantId));
      setSelectedRestaurant(null);
      showToast('success', 'Restaurant deleted successfully!');
    } catch (err) {
      console.error("Failed to delete restaurant:", err);
      showToast('error', 'Failed to delete restaurant. Please try again.');
    }
  };

  // Approve review handler
  const handleApproveReview = async (reviewId) => {
    try {
      await axios.patch(`${API}/api/reviews/${reviewId}/status`, { status: 'approved' }, getAuthHeaders());
      setReviews(prev => prev.map(r => 
        r.id === reviewId ? { ...r, status: 'approved' } : r
      ));
      if (selectedReview?.id === reviewId) {
        setSelectedReview({ ...selectedReview, status: 'approved' });
      }
      // Update stats
      setReviewStats(prev => ({
        ...prev,
        pending_reviews: prev.pending_reviews - 1,
        approved_reviews: prev.approved_reviews + 1
      }));
      showToast('success', 'Review approved successfully!');
    } catch (err) {
      console.error("Failed to approve review:", err);
      showToast('error', 'Failed to approve review. Please try again.');
    }
  };

  // Reject review handler
  const handleRejectReview = async (reviewId) => {
    if (!window.confirm("Are you sure you want to reject this review?")) return;
    
    try {
      await axios.patch(`${API}/api/reviews/${reviewId}/status`, { status: 'rejected' }, getAuthHeaders());
      setReviews(prev => prev.map(r => 
        r.id === reviewId ? { ...r, status: 'rejected' } : r
      ));
      if (selectedReview?.id === reviewId) {
        setSelectedReview({ ...selectedReview, status: 'rejected' });
      }
      // Update stats
      setReviewStats(prev => ({
        ...prev,
        pending_reviews: prev.pending_reviews - 1,
        rejected_reviews: prev.rejected_reviews + 1
      }));
      showToast('success', 'Review rejected successfully!');
    } catch (err) {
      console.error("Failed to reject review:", err);
      showToast('error', 'Failed to reject review. Please try again.');
    }
  };

  // Delete review handler
  const handleDeleteReview = async (reviewId) => {
    if (!window.confirm("Are you sure you want to delete this review? This action cannot be undone.")) return;
    
    try {
      await axios.delete(`${API}/api/reviews/${reviewId}`, getAuthHeaders());
      setReviews(prev => prev.filter(r => r.id !== reviewId));
      setSelectedReview(null);
      // Update stats
      setReviewStats(prev => ({
        ...prev,
        total_reviews: prev.total_reviews - 1
      }));
      showToast('success', 'Review deleted successfully!');
    } catch (err) {
      console.error("Failed to delete review:", err);
      showToast('error', 'Failed to delete review. Please try again.');
    }
  };

  // Toast notification
  const [toast, setToast] = useState(null);
  const showToast = (type, message) => {
    setToast({ type, message });
    setTimeout(() => setToast(null), 3000);
  };

  // Sign Out handler
  const handleSignOut = async () => {
    try {
      await axios.post(`${API}/api/admin/logout`, {}, getAuthHeaders());
      localStorage.removeItem("adminToken");
      localStorage.removeItem("adminActivityId");
      localStorage.removeItem("admin");
      navigate("/admin/login");
    } catch (err) {
      console.error("Sign-out failed:", err);
      localStorage.removeItem("adminToken");
      localStorage.removeItem("adminActivityId");
      localStorage.removeItem("admin");
      navigate("/admin/login");
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-gradient-to-br from-slate-50 via-blue-50/20 to-slate-100">
      {/* Toast Notification */}
      {toast && (
        <div className="fixed top-6 right-6 z-50 animate-in slide-in-from-right duration-300">
          <div className={`px-6 py-4 rounded-xl shadow-2xl border-l-4 ${
            toast.type === 'success' 
              ? 'bg-success-bg border-success text-success' 
              : 'bg-rose-50 border-rose-500 text-rose-800'
          }`}>
            <div className="flex items-center gap-3">
              {toast.type === 'success' ? (
                <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                </svg>
              ) : (
                <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
                </svg>
              )}
              <span className="font-semibold">{toast.message}</span>
            </div>
          </div>
        </div>
      )}

      {/* Professional Header */}
      <header className="relative bg-gradient-to-r from-navy-900 via-navy-800 to-navy-900 text-white shadow-2xl overflow-hidden">
        {/* Animated Background */}
        <div className="absolute inset-0 opacity-10">
          <div className="absolute top-0 left-1/4 w-96 h-96 bg-navy-600 rounded-full blur-3xl animate-pulse"></div>
          <div className="absolute bottom-0 right-1/4 w-96 h-96 bg-blue-500 rounded-full blur-3xl animate-pulse" style={{ animationDelay: '1s' }}></div>
        </div>

        <div className="relative max-w-7xl mx-auto px-6 py-8">
          <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
            <div className="flex items-center gap-4">
              <div className="p-4 bg-gradient-to-br from-navy-600 to-blue-600 rounded-2xl shadow-xl">
                <svg className="w-8 h-8 text-white" fill="currentColor" viewBox="0 0 20 20">
                  <path d="M3 4a1 1 0 011-1h12a1 1 0 011 1v2a1 1 0 01-1 1H4a1 1 0 01-1-1V4zM3 10a1 1 0 011-1h6a1 1 0 011 1v6a1 1 0 01-1 1H4a1 1 0 01-1-1v-6zM14 9a1 1 0 00-1 1v6a1 1 0 001 1h2a1 1 0 001-1v-6a1 1 0 00-1-1h-2z" />
                </svg>
              </div>
              <div>
                <h1 className="text-4xl font-black tracking-tight bg-gradient-to-r from-white to-slate-300 bg-clip-text text-transparent">
                  Admin Dashboard
                </h1>
                <p className="text-slate-400 text-sm mt-1 font-medium">Tourism Management System</p>
              </div>
            </div>
            
            <div className="flex items-center gap-4">
              <div className="hidden md:flex items-center gap-2 bg-white/10 backdrop-blur-sm rounded-xl px-4 py-2 border border-white/20">
                <div className="w-2 h-2 bg-success-bg rounded-full animate-pulse"></div>
                <span className="text-sm font-semibold text-slate-200">System Online</span>
              </div>
              
              <button
                onClick={handleSignOut}
                className="group relative px-6 py-3 bg-gradient-to-r from-rose-500 to-red-600 hover:from-rose-600 hover:to-red-700 rounded-xl font-bold transition-all duration-300 shadow-xl hover:shadow-2xl transform hover:scale-105 overflow-hidden"
              >
                <span className="relative z-10 flex items-center gap-2">
                  <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M3 3a1 1 0 00-1 1v12a1 1 0 102 0V4a1 1 0 00-1-1zm10.293 9.293a1 1 0 001.414 1.414l3-3a1 1 0 000-1.414l-3-3a1 1 0 10-1.414 1.414L14.586 9H7a1 1 0 100 2h7.586l-1.293 1.293z" clipRule="evenodd" />
                  </svg>
                  Sign Out
                </span>
                <div className="absolute inset-0 bg-gradient-to-r from-white/0 via-white/20 to-white/0 transform -skew-x-12 -translate-x-full group-hover:translate-x-full transition-transform duration-1000"></div>
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Professional Navigation Tabs */}
      <div className="bg-white border-b border-slate-200 shadow-sm sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-6">
          <div className="flex gap-1">
            <button
              onClick={() => setActiveTab('overview')}
              className={`relative px-8 py-4 font-bold transition-all duration-300 ${
                activeTab === 'overview'
                  ? 'text-navy-600'
                  : 'text-slate-600 hover:text-slate-800'
              }`}
            >
              <div className="flex items-center gap-3">
                <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                  <path d="M3 4a1 1 0 011-1h12a1 1 0 011 1v2a1 1 0 01-1 1H4a1 1 0 01-1-1V4zM3 10a1 1 0 011-1h6a1 1 0 011 1v6a1 1 0 01-1 1H4a1 1 0 01-1-1v-6zM14 9a1 1 0 00-1 1v6a1 1 0 001 1h2a1 1 0 001-1v-6a1 1 0 00-1-1h-2z" />
                </svg>
                <span>Overview</span>
              </div>
              {activeTab === 'overview' && (
                <div className="absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r from-navy-600 to-blue-500 rounded-t-full"></div>
              )}
            </button>
            
            <button
              onClick={() => setActiveTab('places')}
              className={`relative px-8 py-4 font-bold transition-all duration-300 ${
                activeTab === 'places'
                  ? 'text-navy-600'
                  : 'text-slate-600 hover:text-slate-800'
              }`}
            >
              <div className="flex items-center gap-3">
                <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M5.05 4.05a7 7 0 119.9 9.9L10 18.9l-4.95-4.95a7 7 0 010-9.9zM10 11a2 2 0 100-4 2 2 0 000 4z" clipRule="evenodd" />
                </svg>
                <span>All Submissions</span>
                {(submittedPlaces.length + submittedHotels.length + submittedRestaurants.length) > 0 && (
                  <span className="px-2.5 py-0.5 bg-gradient-to-r from-navy-600 to-blue-500 text-white text-xs font-black rounded-full shadow-lg">
                    {submittedPlaces.length + submittedHotels.length + submittedRestaurants.length}
                  </span>
                )}
              </div>
              {activeTab === 'places' && (
                <div className="absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r from-navy-600 to-blue-500 rounded-t-full"></div>
              )}
            </button>

            <button
              onClick={() => setActiveTab('reviews')}
              className={`relative px-8 py-4 font-bold transition-all duration-300 ${
                activeTab === 'reviews'
                  ? 'text-navy-600'
                  : 'text-slate-600 hover:text-slate-800'
              }`}
            >
              <div className="flex items-center gap-3">
                <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                  <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
                </svg>
                <span>Reviews</span>
                {reviewStats.pending_reviews > 0 && (
                  <span className="px-2.5 py-0.5 bg-gradient-to-r from-amber-500 to-orange-500 text-white text-xs font-black rounded-full shadow-lg">
                    {reviewStats.pending_reviews}
                  </span>
                )}
              </div>
              {activeTab === 'reviews' && (
                <div className="absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r from-navy-600 to-blue-500 rounded-t-full"></div>
              )}
            </button>

            <button
              onClick={() => { setActiveTab('users'); fetchUsers(); }}
              className={`relative px-8 py-4 font-bold transition-all duration-300 ${
                activeTab === 'users'
                  ? 'text-navy-600'
                  : 'text-slate-600 hover:text-slate-800'
              }`}
            >
              <div className="flex items-center gap-3">
                <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                  <path d="M9 6a3 3 0 11-6 0 3 3 0 016 0zM17 6a3 3 0 11-6 0 3 3 0 016 0zM12.93 17c.046-.327.07-.66.07-1a6.97 6.97 0 00-1.5-4.33A5 5 0 0119 16v1h-6.07zM6 11a5 5 0 015 5v1H1v-1a5 5 0 015-5z" />
                </svg>
                <span>Users</span>
              </div>
              {activeTab === 'users' && (
                <div className="absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r from-navy-600 to-blue-500 rounded-t-full"></div>
              )}
            </button>

            <button
              onClick={() => { setActiveTab('searches'); fetchSearchHistory(); }}
              className={`relative px-8 py-4 font-bold transition-all duration-300 ${
                activeTab === 'searches'
                  ? 'text-navy-600'
                  : 'text-slate-600 hover:text-slate-800'
              }`}
            >
              <div className="flex items-center gap-3">
                <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M8 4a4 4 0 100 8 4 4 0 000-8zM2 8a6 6 0 1110.89 3.476l4.817 4.817a1 1 0 01-1.414 1.414l-4.816-4.816A6 6 0 012 8z" clipRule="evenodd" />
                </svg>
                <span>Search History</span>
              </div>
              {activeTab === 'searches' && (
                <div className="absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r from-navy-600 to-blue-500 rounded-t-full"></div>
              )}
            </button>

            <button
              onClick={() => setActiveTab('providers')}
              className={`relative px-8 py-4 font-bold transition-all duration-300 ${
                activeTab === 'providers' ? 'text-navy-600' : 'text-slate-600 hover:text-slate-800'
              }`}
            >
              <span>Local help</span>
              {activeTab === 'providers' && (
                <div className="absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r from-navy-600 to-blue-500 rounded-t-full"></div>
              )}
            </button>
          </div>
        </div>
      </div>

      {/* Main content */}
      <main className="p-6 flex-1 max-w-7xl mx-auto w-full">
        {activeTab === 'overview' ? (
          <div className="space-y-6">
            <UserStatsCard />
            
            {/* Admin activity info */}
            <div className="p-6 bg-white shadow-lg rounded-xl border border-slate-200">
              <div className="flex items-center gap-3 mb-4">
                <div className="p-3 bg-blue-100 rounded-lg">
                  <svg className="w-6 h-6 text-blue-600" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M10 9a3 3 0 100-6 3 3 0 000 6zm-7 9a7 7 0 1114 0H3z" clipRule="evenodd" />
                  </svg>
                </div>
                <h3 className="text-lg font-bold text-slate-800">Admin Activity</h3>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="p-4 bg-gradient-to-br from-success to-navy-800 rounded-lg border border-success">
                  <p className="text-sm text-success font-semibold mb-1">Last Login</p>
                  <p className="text-lg font-bold text-success">{lastLoginTime || "N/A"}</p>
                </div>
                <div className="p-4 bg-gradient-to-br from-rose-50 to-red-50 rounded-lg border border-rose-200">
                  <p className="text-sm text-rose-700 font-semibold mb-1">Last Logout</p>
                  <p className="text-lg font-bold text-rose-900">{lastLogoutTime || "N/A"}</p>
                </div>
              </div>
            </div>

            {/* Detailed Stats Grid */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {/* Place Submissions Stats */}
              <div className="bg-white p-6 rounded-xl shadow-lg border border-slate-200">
                <div className="flex items-center gap-3 mb-4">
                  <div className="p-3 bg-navy-100 rounded-lg">
                    <svg className="w-6 h-6 text-navy-600" fill="currentColor" viewBox="0 0 20 20">
                      <path fillRule="evenodd" d="M5.05 4.05a7 7 0 119.9 9.9L10 18.9l-4.95-4.95a7 7 0 010-9.9zM10 11a2 2 0 100-4 2 2 0 000 4z" clipRule="evenodd" />
                    </svg>
                  </div>
                  <h3 className="text-lg font-bold text-slate-800">Place Submissions</h3>
                </div>
                <div className="space-y-3">
                  <div className="flex items-center justify-between p-3 bg-success-bg rounded-lg">
                    <span className="text-sm font-semibold text-success">Approved</span>
                    <span className="text-lg font-black text-success">{submittedPlaces.filter(p => p.status === 'approved').length || 0}</span>
                  </div>
                  <div className="flex items-center justify-between p-3 bg-amber-50 rounded-lg">
                    <span className="text-sm font-semibold text-amber-700">Pending</span>
                    <span className="text-lg font-black text-amber-900">{submittedPlaces.filter(p => p.status === 'pending').length || 0}</span>
                  </div>
                  <div className="flex items-center justify-between p-3 bg-rose-50 rounded-lg">
                    <span className="text-sm font-semibold text-rose-700">Rejected</span>
                    <span className="text-lg font-black text-rose-900">{submittedPlaces.filter(p => p.status === 'rejected').length || 0}</span>
                  </div>
                </div>
              </div>

              {/* Hotel Submissions Stats */}
              <div className="bg-white p-6 rounded-xl shadow-lg border border-slate-200">
                <div className="flex items-center gap-3 mb-4">
                  <div className="p-3 bg-blue-100 rounded-lg">
                    <svg className="w-6 h-6 text-blue-600" fill="currentColor" viewBox="0 0 20 20">
                      <path d="M10.707 2.293a1 1 0 00-1.414 0l-7 7a1 1 0 001.414 1.414L4 10.414V17a1 1 0 001 1h2a1 1 0 001-1v-2a1 1 0 011-1h2a1 1 0 011 1v2a1 1 0 001 1h2a1 1 0 001-1v-6.586l.293.293a1 1 0 001.414-1.414l-7-7z" />
                    </svg>
                  </div>
                  <h3 className="text-lg font-bold text-slate-800">Hotel Submissions</h3>
                </div>
                <div className="space-y-3">
                  <div className="flex items-center justify-between p-3 bg-success-bg rounded-lg">
                    <span className="text-sm font-semibold text-success">Approved</span>
                    <span className="text-lg font-black text-success">{submittedHotels.filter(h => h.status === 'approved').length || 0}</span>
                  </div>
                  <div className="flex items-center justify-between p-3 bg-amber-50 rounded-lg">
                    <span className="text-sm font-semibold text-amber-700">Pending</span>
                    <span className="text-lg font-black text-amber-900">{submittedHotels.filter(h => h.status === 'pending').length || 0}</span>
                  </div>
                  <div className="flex items-center justify-between p-3 bg-rose-50 rounded-lg">
                    <span className="text-sm font-semibold text-rose-700">Rejected</span>
                    <span className="text-lg font-black text-rose-900">{submittedHotels.filter(h => h.status === 'rejected').length || 0}</span>
                  </div>
                </div>
              </div>

              {/* Restaurant Submissions Stats */}
              <div className="bg-white p-6 rounded-xl shadow-lg border border-slate-200">
                <div className="flex items-center gap-3 mb-4">
                  <div className="p-3 bg-orange-100 rounded-lg">
                    <svg className="w-6 h-6 text-orange-600" fill="currentColor" viewBox="0 0 20 20">
                      <path d="M3 1a1 1 0 000 2h1.22l.305 1.222a.997.997 0 00.01.042l1.358 5.43-.893.892C3.74 11.846 4.632 14 6.414 14H15a1 1 0 000-2H6.414l1-1H14a1 1 0 00.894-.553l3-6A1 1 0 0017 3H6.28l-.31-1.243A1 1 0 005 1H3zM16 16.5a1.5 1.5 0 11-3 0 1.5 1.5 0 013 0zM6.5 18a1.5 1.5 0 100-3 1.5 1.5 0 000 3z" />
                    </svg>
                  </div>
                  <h3 className="text-lg font-bold text-slate-800">Restaurant Submissions</h3>
                </div>
                <div className="space-y-3">
                  <div className="flex items-center justify-between p-3 bg-success-bg rounded-lg">
                    <span className="text-sm font-semibold text-success">Approved</span>
                    <span className="text-lg font-black text-success">{submittedRestaurants.filter(r => r.status === 'approved').length || 0}</span>
                  </div>
                  <div className="flex items-center justify-between p-3 bg-amber-50 rounded-lg">
                    <span className="text-sm font-semibold text-amber-700">Pending</span>
                    <span className="text-lg font-black text-amber-900">{submittedRestaurants.filter(r => r.status === 'pending').length || 0}</span>
                  </div>
                  <div className="flex items-center justify-between p-3 bg-rose-50 rounded-lg">
                    <span className="text-sm font-semibold text-rose-700">Rejected</span>
                    <span className="text-lg font-black text-rose-900">{submittedRestaurants.filter(r => r.status === 'rejected').length || 0}</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        ) : activeTab === 'places' ? (
          <div className="space-y-6">
            {/* All Submissions Section */}
            <div className="bg-white rounded-xl shadow-lg border border-slate-200 overflow-hidden">
              <div className="bg-gradient-to-r from-navy-700 to-blue-50 border-b border-slate-200 px-6 py-4">
                <div className="flex items-center justify-between flex-wrap gap-4">
                  <div>
                    <h2 className="text-2xl font-black text-slate-800">All Submissions</h2>
                    <p className="text-sm text-slate-600 mt-1">Review and manage all submissions from the Add Place form</p>
                  </div>
                  
                  {/* Submission Type Filter */}
                  <div className="flex items-center gap-3">
                    <label className="text-sm font-semibold text-slate-700">Filter:</label>
                    <select
                      value={submissionTypeFilter}
                      onChange={(e) => setSubmissionTypeFilter(e.target.value)}
                      className="px-4 py-2 border-2 border-slate-300 rounded-lg text-sm font-semibold text-slate-700 bg-white hover:border-navy-500 focus:border-navy-500 focus:ring-2 focus:ring-navy-500 transition-all"
                    >
                      <option value="all">All Types ({submittedPlaces.length + submittedHotels.length + submittedRestaurants.length})</option>
                      <option value="place">Places Only ({submittedPlaces.length})</option>
                      <option value="hotel">Hotels Only ({submittedHotels.length})</option>
                      <option value="restaurant">Restaurants Only ({submittedRestaurants.length})</option>
                    </select>
                  </div>
                </div>
              </div>

              {loading ? (
                <div className="p-12 text-center">
                  <div className="inline-flex items-center gap-3 text-slate-600">
                    <svg className="animate-spin h-6 w-6" fill="none" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                    </svg>
                    <span className="font-semibold">Loading submissions...</span>
                  </div>
                </div>
              ) : (submittedPlaces.length + submittedHotels.length + submittedRestaurants.length) === 0 ? (
                <div className="p-12 text-center">
                  <div className="inline-flex items-center justify-center w-16 h-16 bg-slate-100 rounded-full mb-4">
                    <svg className="w-8 h-8 text-slate-400" fill="currentColor" viewBox="0 0 20 20">
                      <path fillRule="evenodd" d="M5.05 4.05a7 7 0 119.9 9.9L10 18.9l-4.95-4.95a7 7 0 010-9.9zM10 11a2 2 0 100-4 2 2 0 000 4z" clipRule="evenodd" />
                    </svg>
                  </div>
                  <h3 className="text-lg font-bold text-slate-800 mb-2">No User Submissions Yet</h3>
                  <p className="text-slate-600">Places, hotels, and restaurants submitted through the Add Place form will appear here.</p>
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead className="bg-slate-50 border-b border-slate-200">
                      <tr>
                        <th className="px-6 py-4 text-left text-xs font-bold text-slate-700 uppercase tracking-wider">Name</th>
                        <th className="px-6 py-4 text-left text-xs font-bold text-slate-700 uppercase tracking-wider">Type</th>
                        <th className="px-6 py-4 text-left text-xs font-bold text-slate-700 uppercase tracking-wider">Location</th>
                        <th className="px-6 py-4 text-left text-xs font-bold text-slate-700 uppercase tracking-wider">Details</th>
                        <th className="px-6 py-4 text-left text-xs font-bold text-slate-700 uppercase tracking-wider">Status</th>
                        <th className="px-6 py-4 text-left text-xs font-bold text-slate-700 uppercase tracking-wider">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-200">
                      {/* Places */}
                      {(submissionTypeFilter === 'all' || submissionTypeFilter === 'place') && submittedPlaces.map((place) => (
                        <tr key={`place-${place.id}`} className="hover:bg-slate-50 transition-colors duration-150">
                          <td className="px-6 py-4">
                            <div className="flex items-center gap-3">
                              {place.image_url ? (
                                <img 
                                  src={`${API}${place.image_url}`} 
                                  alt={place.name}
                                  className="w-12 h-12 rounded-lg object-cover border border-slate-200"
                                  onError={(e) => e.target.src = 'https://via.placeholder.com/48?text=No+Image'}
                                />
                              ) : (
                                <div className="w-12 h-12 rounded-lg bg-slate-200 flex items-center justify-center">
                                  <svg className="w-6 h-6 text-slate-400" fill="currentColor" viewBox="0 0 20 20">
                                    <path fillRule="evenodd" d="M4 3a2 2 0 00-2 2v10a2 2 0 002 2h12a2 2 0 002-2V5a2 2 0 00-2-2H4zm12 12H4l4-8 3 6 2-4 3 6z" clipRule="evenodd" />
                                  </svg>
                                </div>
                              )}
                              <div>
                                <p className="font-semibold text-slate-800">{place.name}</p>
                                <p className="text-xs text-slate-500">ID: {place.id}</p>
                              </div>
                            </div>
                          </td>
                          <td className="px-6 py-4">
                            <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold bg-navy-100 text-navy-500">
                              <svg className="w-3 h-3 mr-1" fill="currentColor" viewBox="0 0 20 20">
                                <path fillRule="evenodd" d="M5.05 4.05a7 7 0 119.9 9.9L10 18.9l-4.95-4.95a7 7 0 010-9.9zM10 11a2 2 0 100-4 2 2 0 000 4z" clipRule="evenodd" />
                              </svg>
                              Place
                            </span>
                          </td>
                          <td className="px-6 py-4 text-sm text-slate-600">{place.location || 'N/A'}</td>
                          <td className="px-6 py-4">
                            <span className="inline-flex items-center px-2 py-1 rounded text-xs font-medium bg-slate-100 text-slate-700">
                              {place.type || 'N/A'}
                            </span>
                          </td>
                          <td className="px-6 py-4">
                            <span className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-bold ${
                              place.status === 'pending' 
                                ? 'bg-amber-100 text-amber-700' 
                                : place.status === 'approved'
                                ? 'bg-success-bg text-success'
                                : 'bg-rose-100 text-rose-700'
                            }`}>
                              {place.status === 'pending' && (
                                <svg className="w-3 h-3 mr-1" fill="currentColor" viewBox="0 0 20 20">
                                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-12a1 1 0 10-2 0v4a1 1 0 00.293.707l2.828 2.829a1 1 0 101.415-1.415L11 9.586V6z" clipRule="evenodd" />
                                </svg>
                              )}
                              {place.status === 'approved' && (
                                <svg className="w-3 h-3 mr-1" fill="currentColor" viewBox="0 0 20 20">
                                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                                </svg>
                              )}
                              {place.status === 'rejected' && (
                                <svg className="w-3 h-3 mr-1" fill="currentColor" viewBox="0 0 20 20">
                                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
                                </svg>
                              )}
                              {place.status || 'approved'}
                            </span>
                          </td>
                          <td className="px-6 py-4">
                            <div className="flex items-center gap-2">
                              <button
                                onClick={() => setSelectedPlace(place)}
                                className="px-3 py-1.5 bg-blue-100 text-blue-700 rounded-lg text-xs font-semibold hover:bg-blue-200 transition-colors duration-200"
                              >
                                View
                              </button>
                              {place.status === 'pending' && (
                                <>
                                  <button
                                    onClick={() => handleApprovePlace(place.id)}
                                    className="px-3 py-1.5 bg-success-bg text-success rounded-lg text-xs font-semibold hover:bg-success-bg transition-colors duration-200"
                                  >
                                    Approve
                                  </button>
                                  <button
                                    onClick={() => handleRejectPlace(place.id)}
                                    className="px-3 py-1.5 bg-amber-100 text-amber-700 rounded-lg text-xs font-semibold hover:bg-amber-200 transition-colors duration-200"
                                  >
                                    Reject
                                  </button>
                                </>
                              )}
                              <button
                                onClick={() => handleDeletePlace(place.id)}
                                className="px-3 py-1.5 bg-rose-100 text-rose-700 rounded-lg text-xs font-semibold hover:bg-rose-200 transition-colors duration-200"
                              >
                                Delete
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))}
                      
                      {/* Hotels */}
                      {(submissionTypeFilter === 'all' || submissionTypeFilter === 'hotel') && submittedHotels.map((hotel) => (
                        <tr key={`hotel-${hotel.id}`} className="hover:bg-slate-50 transition-colors duration-150">
                          <td className="px-6 py-4">
                            <div className="flex items-center gap-3">
                              {hotel.image_url ? (
                                <img 
                                  src={`${API}${hotel.image_url}`} 
                                  alt={hotel.name}
                                  className="w-12 h-12 rounded-lg object-cover border border-slate-200"
                                  onError={(e) => e.target.src = 'https://via.placeholder.com/48?text=No+Image'}
                                />
                              ) : (
                                <div className="w-12 h-12 rounded-lg bg-blue-200 flex items-center justify-center">
                                  <svg className="w-6 h-6 text-blue-600" fill="currentColor" viewBox="0 0 20 20">
                                    <path d="M10.707 2.293a1 1 0 00-1.414 0l-7 7a1 1 0 001.414 1.414L4 10.414V17a1 1 0 001 1h2a1 1 0 001-1v-2a1 1 0 011-1h2a1 1 0 011 1v2a1 1 0 001 1h2a1 1 0 001-1v-6.586l.293.293a1 1 0 001.414-1.414l-7-7z" />
                                  </svg>
                                </div>
                              )}
                              <div>
                                <p className="font-semibold text-slate-800">{hotel.name}</p>
                                <p className="text-xs text-slate-500">ID: {hotel.id}</p>
                              </div>
                            </div>
                          </td>
                          <td className="px-6 py-4">
                            <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold bg-blue-100 text-blue-700">
                              <svg className="w-3 h-3 mr-1" fill="currentColor" viewBox="0 0 20 20">
                                <path d="M10.707 2.293a1 1 0 00-1.414 0l-7 7a1 1 0 001.414 1.414L4 10.414V17a1 1 0 001 1h2a1 1 0 001-1v-2a1 1 0 011-1h2a1 1 0 011 1v2a1 1 0 001 1h2a1 1 0 001-1v-6.586l.293.293a1 1 0 001.414-1.414l-7-7z" />
                              </svg>
                              Hotel
                            </span>
                          </td>
                          <td className="px-6 py-4 text-sm text-slate-600">{hotel.location || 'N/A'}</td>
                          <td className="px-6 py-4">
                            <div className="flex flex-col gap-1">
                              <span className="inline-flex items-center px-2 py-1 rounded text-xs font-medium bg-green-100 text-green-700">
                                {hotel.price_range || 'N/A'}
                              </span>
                              {hotel.rating && (
                                <span className="text-xs text-amber-600">⭐ {hotel.rating}</span>
                              )}
                            </div>
                          </td>
                          <td className="px-6 py-4">
                            <span className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-bold ${
                              hotel.status === 'pending' 
                                ? 'bg-amber-100 text-amber-700' 
                                : hotel.status === 'approved'
                                ? 'bg-success-bg text-success'
                                : 'bg-rose-100 text-rose-700'
                            }`}>
                              {hotel.status === 'pending' && (
                                <svg className="w-3 h-3 mr-1" fill="currentColor" viewBox="0 0 20 20">
                                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-12a1 1 0 10-2 0v4a1 1 0 00.293.707l2.828 2.829a1 1 0 101.415-1.415L11 9.586V6z" clipRule="evenodd" />
                                </svg>
                              )}
                              {hotel.status === 'approved' && (
                                <svg className="w-3 h-3 mr-1" fill="currentColor" viewBox="0 0 20 20">
                                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                                </svg>
                              )}
                              {hotel.status === 'rejected' && (
                                <svg className="w-3 h-3 mr-1" fill="currentColor" viewBox="0 0 20 20">
                                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
                                </svg>
                              )}
                              {hotel.status || 'approved'}
                            </span>
                          </td>
                          <td className="px-6 py-4">
                            <div className="flex items-center gap-2">
                              <button
                                onClick={() => setSelectedHotel(hotel)}
                                className="px-3 py-1.5 bg-blue-100 text-blue-700 rounded-lg text-xs font-semibold hover:bg-blue-200 transition-colors duration-200"
                              >
                                View
                              </button>
                              {hotel.status === 'pending' && (
                                <>
                                  <button
                                    onClick={() => handleApproveHotel(hotel.id)}
                                    className="px-3 py-1.5 bg-success-bg text-success rounded-lg text-xs font-semibold hover:bg-success-bg transition-colors duration-200"
                                  >
                                    Approve
                                  </button>
                                  <button
                                    onClick={() => handleRejectHotel(hotel.id)}
                                    className="px-3 py-1.5 bg-amber-100 text-amber-700 rounded-lg text-xs font-semibold hover:bg-amber-200 transition-colors duration-200"
                                  >
                                    Reject
                                  </button>
                                </>
                              )}
                              <button
                                onClick={() => handleDeleteHotel(hotel.id)}
                                className="px-3 py-1.5 bg-rose-100 text-rose-700 rounded-lg text-xs font-semibold hover:bg-rose-200 transition-colors duration-200"
                              >
                                Delete
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))}
                      
                      {/* Restaurants */}
                      {(submissionTypeFilter === 'all' || submissionTypeFilter === 'restaurant') && submittedRestaurants.map((restaurant) => (
                        <tr key={`restaurant-${restaurant.id}`} className="hover:bg-slate-50 transition-colors duration-150">
                          <td className="px-6 py-4">
                            <div className="flex items-center gap-3">
                              {restaurant.image_url ? (
                                <img 
                                  src={`${API}${restaurant.image_url}`} 
                                  alt={restaurant.name}
                                  className="w-12 h-12 rounded-lg object-cover border border-slate-200"
                                  onError={(e) => e.target.src = 'https://via.placeholder.com/48?text=No+Image'}
                                />
                              ) : (
                                <div className="w-12 h-12 rounded-lg bg-orange-200 flex items-center justify-center">
                                  <svg className="w-6 h-6 text-orange-600" fill="currentColor" viewBox="0 0 20 20">
                                    <path d="M3 1a1 1 0 000 2h1.22l.305 1.222a.997.997 0 00.01.042l1.358 5.43-.893.892C3.74 11.846 4.632 14 6.414 14H15a1 1 0 000-2H6.414l1-1H14a1 1 0 00.894-.553l3-6A1 1 0 0017 3H6.28l-.31-1.243A1 1 0 005 1H3zM16 16.5a1.5 1.5 0 11-3 0 1.5 1.5 0 013 0zM6.5 18a1.5 1.5 0 100-3 1.5 1.5 0 000 3z" />
                                  </svg>
                                </div>
                              )}
                              <div>
                                <p className="font-semibold text-slate-800">{restaurant.name}</p>
                                <p className="text-xs text-slate-500">ID: {restaurant.id}</p>
                              </div>
                            </div>
                          </td>
                          <td className="px-6 py-4">
                            <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold bg-orange-100 text-orange-700">
                              <svg className="w-3 h-3 mr-1" fill="currentColor" viewBox="0 0 20 20">
                                <path d="M3 1a1 1 0 000 2h1.22l.305 1.222a.997.997 0 00.01.042l1.358 5.43-.893.892C3.74 11.846 4.632 14 6.414 14H15a1 1 0 000-2H6.414l1-1H14a1 1 0 00.894-.553l3-6A1 1 0 0017 3H6.28l-.31-1.243A1 1 0 005 1H3zM16 16.5a1.5 1.5 0 11-3 0 1.5 1.5 0 013 0zM6.5 18a1.5 1.5 0 100-3 1.5 1.5 0 000 3z" />
                              </svg>
                              Restaurant
                            </span>
                          </td>
                          <td className="px-6 py-4 text-sm text-slate-600">{restaurant.location || 'N/A'}</td>
                          <td className="px-6 py-4">
                            <div className="flex flex-col gap-1">
                              {restaurant.cuisine && (
                                <span className="inline-flex items-center px-2 py-1 rounded text-xs font-medium bg-purple-100 text-purple-700">
                                  {restaurant.cuisine}
                                </span>
                              )}
                              <span className="inline-flex items-center px-2 py-1 rounded text-xs font-medium bg-green-100 text-green-700">
                                {restaurant.price_range || 'N/A'}
                              </span>
                              {restaurant.rating && (
                                <span className="text-xs text-amber-600">⭐ {restaurant.rating}</span>
                              )}
                            </div>
                          </td>
                          <td className="px-6 py-4">
                            <span className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-bold ${
                              restaurant.status === 'pending' 
                                ? 'bg-amber-100 text-amber-700' 
                                : restaurant.status === 'approved'
                                ? 'bg-success-bg text-success'
                                : 'bg-rose-100 text-rose-700'
                            }`}>
                              {restaurant.status === 'pending' && (
                                <svg className="w-3 h-3 mr-1" fill="currentColor" viewBox="0 0 20 20">
                                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-12a1 1 0 10-2 0v4a1 1 0 00.293.707l2.828 2.829a1 1 0 101.415-1.415L11 9.586V6z" clipRule="evenodd" />
                                </svg>
                              )}
                              {restaurant.status === 'approved' && (
                                <svg className="w-3 h-3 mr-1" fill="currentColor" viewBox="0 0 20 20">
                                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                                </svg>
                              )}
                              {restaurant.status === 'rejected' && (
                                <svg className="w-3 h-3 mr-1" fill="currentColor" viewBox="0 0 20 20">
                                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
                                </svg>
                              )}
                              {restaurant.status || 'approved'}
                            </span>
                          </td>
                          <td className="px-6 py-4">
                            <div className="flex items-center gap-2">
                              <button
                                onClick={() => setSelectedRestaurant(restaurant)}
                                className="px-3 py-1.5 bg-blue-100 text-blue-700 rounded-lg text-xs font-semibold hover:bg-blue-200 transition-colors duration-200"
                              >
                                View
                              </button>
                              {restaurant.status === 'pending' && (
                                <>
                                  <button
                                    onClick={() => handleApproveRestaurant(restaurant.id)}
                                    className="px-3 py-1.5 bg-success-bg text-success rounded-lg text-xs font-semibold hover:bg-success-bg transition-colors duration-200"
                                  >
                                    Approve
                                  </button>
                                  <button
                                    onClick={() => handleRejectRestaurant(restaurant.id)}
                                    className="px-3 py-1.5 bg-amber-100 text-amber-700 rounded-lg text-xs font-semibold hover:bg-amber-200 transition-colors duration-200"
                                  >
                                    Reject
                                  </button>
                                </>
                              )}
                              <button
                                onClick={() => handleDeleteRestaurant(restaurant.id)}
                                className="px-3 py-1.5 bg-rose-100 text-rose-700 rounded-lg text-xs font-semibold hover:bg-rose-200 transition-colors duration-200"
                              >
                                Delete
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        ) : activeTab === 'reviews' ? (
          <div className="space-y-6">
            {/* Reviews Section */}
            <div className="bg-white rounded-xl shadow-lg border border-slate-200 overflow-hidden">
              <div className="bg-gradient-to-r from-purple-50 to-pink-50 border-b border-slate-200 px-6 py-4">
                <h2 className="text-2xl font-black text-slate-800">User Reviews</h2>
                <p className="text-sm text-slate-600 mt-1">Review and manage reviews submitted by users through the Write a Review form</p>
              </div>

              {loading ? (
                <div className="p-12 text-center">
                  <div className="inline-flex items-center gap-3 text-slate-600">
                    <svg className="animate-spin h-6 w-6" fill="none" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                    </svg>
                    <span className="font-semibold">Loading reviews...</span>
                  </div>
                </div>
              ) : reviews.length === 0 ? (
                <div className="p-12 text-center">
                  <div className="inline-flex items-center justify-center w-16 h-16 bg-slate-100 rounded-full mb-4">
                    <svg className="w-8 h-8 text-slate-400" fill="currentColor" viewBox="0 0 20 20">
                      <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
                    </svg>
                  </div>
                  <h3 className="text-lg font-bold text-slate-800 mb-2">No Reviews Yet</h3>
                  <p className="text-slate-600">Reviews submitted by users through the Write a Review form will appear here.</p>
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead className="bg-slate-50 border-b border-slate-200">
                      <tr>
                        <th className="px-6 py-4 text-left text-xs font-bold text-slate-700 uppercase tracking-wider">Reviewer</th>
                        <th className="px-6 py-4 text-left text-xs font-bold text-slate-700 uppercase tracking-wider">Place</th>
                        <th className="px-6 py-4 text-left text-xs font-bold text-slate-700 uppercase tracking-wider">Rating</th>
                        <th className="px-6 py-4 text-left text-xs font-bold text-slate-700 uppercase tracking-wider">Type</th>
                        <th className="px-6 py-4 text-left text-xs font-bold text-slate-700 uppercase tracking-wider">Status</th>
                        <th className="px-6 py-4 text-left text-xs font-bold text-slate-700 uppercase tracking-wider">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-200">
                      {reviews.map((review) => (
                        <tr key={review.id} className="hover:bg-slate-50 transition-colors duration-150">
                          <td className="px-6 py-4">
                            <div>
                              <p className="font-semibold text-slate-800">{review.name}</p>
                              <p className="text-xs text-slate-500">{review.email}</p>
                            </div>
                          </td>
                          <td className="px-6 py-4">
                            <p className="font-medium text-slate-700">{review.place}</p>
                            {review.visit_date && (
                              <p className="text-xs text-slate-500">Visited: {review.visit_date}</p>
                            )}
                          </td>
                          <td className="px-6 py-4">
                            <div className="flex items-center gap-1">
                              {[...Array(5)].map((_, i) => (
                                <svg
                                  key={i}
                                  className={`w-4 h-4 ${i < review.rating ? 'text-amber-400' : 'text-slate-300'}`}
                                  fill="currentColor"
                                  viewBox="0 0 20 20"
                                >
                                  <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
                                </svg>
                              ))}
                              <span className="ml-2 text-sm font-bold text-slate-700">{review.rating}/5</span>
                            </div>
                          </td>
                          <td className="px-6 py-4">
                            <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold bg-purple-100 text-purple-700">
                              {review.type}
                            </span>
                          </td>
                          <td className="px-6 py-4">
                            <span className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-bold ${
                              review.status === 'pending' 
                                ? 'bg-orange-100 text-orange-700' 
                                : review.status === 'approved'
                                ? 'bg-success-bg text-success'
                                : 'bg-rose-100 text-rose-700'
                            }`}>
                              {review.status === 'pending' && '⏳ '}
                              {review.status === 'approved' && '✓ '}
                              {review.status === 'rejected' && '✗ '}
                              {review.status || 'pending'}
                            </span>
                          </td>
                          <td className="px-6 py-4">
                            <div className="flex items-center gap-2">
                              <button
                                onClick={() => setSelectedReview(review)}
                                className="px-3 py-1.5 bg-blue-100 text-blue-700 rounded-lg text-xs font-semibold hover:bg-blue-200 transition-colors duration-200"
                              >
                                View
                              </button>
                              {review.status === 'pending' && (
                                <>
                                  <button
                                    onClick={() => handleApproveReview(review.id)}
                                    className="px-3 py-1.5 bg-success-bg text-success rounded-lg text-xs font-semibold hover:bg-success-bg transition-colors duration-200"
                                  >
                                    Approve
                                  </button>
                                  <button
                                    onClick={() => handleRejectReview(review.id)}
                                    className="px-3 py-1.5 bg-amber-100 text-amber-700 rounded-lg text-xs font-semibold hover:bg-amber-200 transition-colors duration-200"
                                  >
                                    Reject
                                  </button>
                                </>
                              )}
                              <button
                                onClick={() => handleDeleteReview(review.id)}
                                className="px-3 py-1.5 bg-rose-100 text-rose-700 rounded-lg text-xs font-semibold hover:bg-rose-200 transition-colors duration-200"
                              >
                                Delete
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        ) : activeTab === 'users' ? (
          <div className="space-y-6">
            <div className="bg-white rounded-xl shadow-lg border border-slate-200 overflow-hidden">
              <div className="bg-gradient-to-r from-navy-700 to-blue-50 border-b border-slate-200 px-6 py-4 flex items-center justify-between flex-wrap gap-4">
                <div>
                  <h2 className="text-2xl font-black text-slate-800">All Users</h2>
                  <p className="text-sm text-slate-600 mt-1">Every user who has logged in — with full session history</p>
                </div>
                <div className="flex gap-3">
                  <input
                    type="text"
                    placeholder="Search by name or email…"
                    value={userSearch}
                    onChange={(e) => setUserSearch(e.target.value)}
                    className="px-4 py-2 border-2 border-slate-300 rounded-lg text-sm focus:border-navy-500 focus:ring-2 focus:ring-navy-500 outline-none"
                  />
                  <button
                    onClick={fetchUsers}
                    className="px-4 py-2 bg-crimson-500 text-white rounded-lg text-sm font-semibold hover:bg-crimson-600 transition-colors"
                  >
                    Refresh
                  </button>
                  <button
                    onClick={async () => {
                      const auth = getAuthHeaders();
                      if (!auth) return;
                      try {
                        
                        await axios.post(`${API}/api/admin/users/sync-from-clerk`, {}, auth);
                        fetchUsers();
                      } catch (err) {
                        console.error('Clerk sync failed:', err);
                      }
                    }}
                    className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-semibold hover:bg-blue-700 transition-colors"
                  >
                    Sync from Clerk
                  </button>
                </div>
              </div>

              {usersLoading ? (
                <div className="p-12 text-center text-slate-500 font-semibold">Loading users…</div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead className="bg-slate-50 border-b border-slate-200">
                      <tr>
                        {['User', 'Email', 'Status', 'Total Logins', 'Last Login', 'Last Logout', 'Actions'].map(h => (
                          <th key={h} className="px-5 py-3 text-left text-xs font-black text-slate-500 uppercase tracking-wider">{h}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {users
                        .filter(u =>
                          !userSearch ||
                          u.name?.toLowerCase().includes(userSearch.toLowerCase()) ||
                          u.email?.toLowerCase().includes(userSearch.toLowerCase())
                        )
                        .map(u => (
                          <tr key={u.clerk_id} className="hover:bg-slate-50 transition-colors">
                            <td className="px-5 py-4">
                              <div className="flex items-center gap-3">
                                {u.avatar_url
                                  ? <img src={u.avatar_url} alt="" className="w-8 h-8 rounded-full object-cover" />
                                  : <div className="w-8 h-8 rounded-full bg-navy-100 flex items-center justify-center text-navy-500 font-bold text-sm">{(u.name || u.email || '?')[0].toUpperCase()}</div>
                                }
                                <span className="font-semibold text-slate-800">{u.name || '—'}</span>
                              </div>
                            </td>
                            <td className="px-5 py-4 text-slate-600">{u.email}</td>
                            <td className="px-5 py-4">
                              <span className={`px-2 py-1 rounded-full text-xs font-bold ${u.is_active ? 'bg-success-bg text-success' : 'bg-rose-100 text-rose-700'}`}>
                                {u.is_active ? 'Active' : 'Inactive'}
                              </span>
                            </td>
                            <td className="px-5 py-4 font-bold text-slate-700">{u.total_logins ?? 0}</td>
                            <td className="px-5 py-4 text-slate-600 text-xs">
                              {u.last_login ? new Date(u.last_login).toLocaleString() : '—'}
                            </td>
                            <td className="px-5 py-4 text-slate-600 text-xs">
                              {u.last_logout ? new Date(u.last_logout).toLocaleString() : '—'}
                            </td>
                            <td className="px-5 py-4">
                              <button
                                onClick={() => setSelectedUser(u)}
                                className="px-3 py-1.5 bg-blue-100 text-blue-700 rounded-lg text-xs font-semibold hover:bg-blue-200 transition-colors"
                              >
                                View History
                              </button>
                            </td>
                          </tr>
                        ))}
                    </tbody>
                  </table>
                  {users.length === 0 && (
                    <div className="p-12 text-center text-slate-400">No users found. Users appear here after their first login.</div>
                  )}
                </div>
              )}
            </div>
          </div>
        ) : activeTab === 'searches' ? (
          <div className="space-y-4">
            <div className="bg-white rounded-xl shadow-lg border border-slate-200 overflow-hidden">
              <div className="bg-gradient-to-r from-purple-50 to-pink-50 border-b border-slate-200 px-6 py-4 flex items-center justify-between flex-wrap gap-4">
                <div>
                  <h2 className="text-2xl font-black text-slate-800">Search History</h2>
                  <p className="text-sm text-slate-600 mt-1">All searches made by users</p>
                </div>
                <div className="flex gap-3">
                  <input
                    type="text"
                    placeholder="Filter by query or user…"
                    value={searchHistoryFilter}
                    onChange={e => { setSearchHistoryFilter(e.target.value); fetchSearchHistory(e.target.value); }}
                    className="px-4 py-2 border-2 border-slate-300 rounded-lg text-sm focus:border-navy-500 outline-none"
                  />
                  <button onClick={() => fetchSearchHistory(searchHistoryFilter)}
                    className="px-4 py-2 bg-crimson-500 text-white rounded-lg text-sm font-semibold hover:bg-crimson-600">
                    Refresh
                  </button>
                </div>
              </div>
              {searchHistoryLoading ? (
                <div className="p-12 text-center text-slate-500">Loading…</div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead className="bg-slate-50 border-b border-slate-200">
                      <tr>
                        {['User', 'Search Query', 'Category', 'Results', 'Date & Time'].map(h => (
                          <th key={h} className="px-5 py-3 text-left text-xs font-black text-slate-500 uppercase tracking-wider">{h}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {searchHistory.length === 0 ? (
                        <tr><td colSpan={5} className="px-5 py-12 text-center text-slate-400">No search history yet.</td></tr>
                      ) : searchHistory.map(h => (
                        <tr key={h.id} className="hover:bg-slate-50 transition-colors">
                          <td className="px-5 py-3 font-semibold text-slate-700">{h.user}</td>
                          <td className="px-5 py-3">
                            <span className="px-2 py-1 bg-navy-50 text-navy-500 rounded font-semibold">{h.query}</span>
                          </td>
                          <td className="px-5 py-3 text-slate-500 capitalize">{h.type || 'all'}</td>
                          <td className="px-5 py-3 text-slate-500">{h.results}</td>
                          <td className="px-5 py-3 text-slate-400 text-xs">
                            {h.at ? new Date(h.at).toLocaleString() : '—'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        ) : activeTab === 'providers' ? (
          <ProvidersModeration getAuthHeaders={getAuthHeaders} />
        ) : null}
      </main>

      {/* User Session History Modal */}
      {selectedUser && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl w-full max-w-2xl shadow-2xl max-h-[90vh] overflow-y-auto">
            <div className="sticky top-0 bg-gradient-to-r from-navy-600 to-blue-500 p-6 rounded-t-2xl flex items-center justify-between">
              <div>
                <h3 className="text-xl font-black text-white">{selectedUser.name || selectedUser.email}</h3>
                <p className="text-navy-500 text-sm mt-0.5">{selectedUser.email} · {selectedUser.total_logins} total logins</p>
              </div>
              <button onClick={() => setSelectedUser(null)} className="p-2 hover:bg-white/20 rounded-lg transition-colors">
                <svg className="w-6 h-6 text-white" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" clipRule="evenodd" />
                </svg>
              </button>
            </div>
            <div className="p-6 space-y-4">
              {/* Activity counts */}
              <div className="grid grid-cols-3 gap-3">
                {[
                  { label: 'Reviews', val: selectedUser.activity?.review_count ?? 0 },
                  { label: 'Wishlists', val: selectedUser.activity?.wishlist_count ?? 0 },
                  { label: 'Bookings', val: selectedUser.activity?.booking_count ?? 0 },
                  { label: 'Searches', val: selectedUser.activity?.search_count ?? 0 },
                  { label: 'Itineraries', val: selectedUser.activity?.itinerary_count ?? 0 },
                  { label: 'Place Views', val: selectedUser.activity?.place_views ?? 0 },
                ].map(item => (
                  <div key={item.label} className="p-3 bg-slate-50 rounded-lg text-center border border-slate-100">
                    <p className="text-xl font-black text-slate-800">{item.val}</p>
                    <p className="text-xs text-slate-500 font-semibold mt-0.5">{item.label}</p>
                  </div>
                ))}
              </div>

              {/* Session history */}
              <div>
                <h4 className="text-sm font-black text-slate-700 uppercase tracking-wide mb-3">Login History</h4>
                {(selectedUser.recent_sessions?.length > 0) ? (
                  <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
                    {selectedUser.recent_sessions.map((s, i) => (
                      <div key={i} className="flex items-start justify-between p-3 bg-slate-50 rounded-lg border border-slate-100 text-xs">
                        <div>
                          <p className="font-semibold text-slate-700">Login: {s.login_at ? new Date(s.login_at).toLocaleString() : '—'}</p>
                          <p className="text-slate-500 mt-0.5">Logout: {s.logout_at ? new Date(s.logout_at).toLocaleString() : 'Still active'}</p>
                          {s.ip && <p className="text-slate-400 mt-0.5">IP: {s.ip}</p>}
                        </div>
                        {s.duration_seconds != null && (
                          <span className="px-2 py-1 bg-navy-100 text-navy-500 rounded font-bold whitespace-nowrap">
                            {Math.round(s.duration_seconds / 60)}m
                          </span>
                        )}
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-slate-400 text-sm">No session history yet.</p>
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Place Detail Modal */}
      {selectedPlace && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl w-full max-w-2xl shadow-2xl max-h-[90vh] overflow-y-auto">
            <div className="sticky top-0 bg-gradient-to-r from-navy-600 to-blue-500 p-6 rounded-t-2xl">
              <div className="flex items-center justify-between">
                <h3 className="text-2xl font-black text-white">Place Details</h3>
                <button
                  onClick={() => setSelectedPlace(null)}
                  className="p-2 hover:bg-white/20 rounded-lg transition-colors duration-200"
                >
                  <svg className="w-6 h-6 text-white" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" clipRule="evenodd" />
                  </svg>
                </button>
              </div>
            </div>

            <div className="p-6 space-y-6">
              {selectedPlace.image_url && (
                <img 
                  src={`${API}${selectedPlace.image_url}`}
                  alt={selectedPlace.name}
                  className="w-full h-64 object-cover rounded-xl border border-slate-200"
                  onError={(e) => e.target.src = 'https://via.placeholder.com/800x400?text=No+Image'}
                />
              )}

              <div className="space-y-4">
                <div>
                  <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Name</label>
                  <p className="text-lg font-semibold text-slate-800 mt-1">{selectedPlace.name}</p>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Location</label>
                    <p className="text-slate-800 mt-1">{selectedPlace.location || 'N/A'}</p>
                  </div>
                  <div>
                    <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Type</label>
                    <p className="text-slate-800 mt-1">{selectedPlace.type || 'N/A'}</p>
                  </div>
                </div>

                <div>
                  <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Status</label>
                  <div className="mt-2">
                    <span className={`inline-flex items-center px-4 py-2 rounded-lg text-sm font-bold ${
                      selectedPlace.status === 'pending' 
                        ? 'bg-amber-100 text-amber-700' 
                        : selectedPlace.status === 'approved'
                        ? 'bg-success-bg text-success'
                        : 'bg-rose-100 text-rose-700'
                    }`}>
                      {selectedPlace.status === 'pending' && (
                        <svg className="w-4 h-4 mr-2" fill="currentColor" viewBox="0 0 20 20">
                          <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-12a1 1 0 10-2 0v4a1 1 0 00.293.707l2.828 2.829a1 1 0 101.415-1.415L11 9.586V6z" clipRule="evenodd" />
                        </svg>
                      )}
                      {selectedPlace.status === 'approved' && (
                        <svg className="w-4 h-4 mr-2" fill="currentColor" viewBox="0 0 20 20">
                          <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                        </svg>
                      )}
                      {selectedPlace.status === 'rejected' && (
                        <svg className="w-4 h-4 mr-2" fill="currentColor" viewBox="0 0 20 20">
                          <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
                        </svg>
                      )}
                      {selectedPlace.status ? selectedPlace.status.toUpperCase() : 'APPROVED'}
                    </span>
                  </div>
                </div>

                <div>
                  <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Description</label>
                  <p className="text-slate-700 mt-1 leading-relaxed">{selectedPlace.description || 'No description provided'}</p>
                </div>

                <div>
                  <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Tags</label>
                  <div className="flex flex-wrap gap-2 mt-2">
                    {selectedPlace.tags ? selectedPlace.tags.split(',').map((tag, idx) => (
                      <span key={idx} className="px-3 py-1 bg-navy-100 text-navy-500 rounded-full text-sm font-semibold">
                        #{tag.trim()}
                      </span>
                    )) : <span className="text-slate-500">No tags</span>}
                  </div>
                </div>
              </div>

              <div className="flex gap-3 pt-4 border-t border-slate-200">
                <button
                  onClick={() => setSelectedPlace(null)}
                  className="flex-1 px-4 py-3 bg-slate-100 text-slate-700 rounded-xl font-semibold hover:bg-slate-200 transition-colors duration-200"
                >
                  Close
                </button>
                {selectedPlace.status === 'pending' && (
                  <>
                    <button
                      onClick={() => {
                        handleApprovePlace(selectedPlace.id);
                      }}
                      className="flex-1 px-4 py-3 bg-gradient-to-r from-success to-green-600 text-white rounded-xl font-semibold hover:from-success hover:to-green-700 transition-all duration-200 shadow-lg"
                    >
                      Approve
                    </button>
                    <button
                      onClick={() => {
                        handleRejectPlace(selectedPlace.id);
                      }}
                      className="flex-1 px-4 py-3 bg-gradient-to-r from-amber-500 to-orange-600 text-white rounded-xl font-semibold hover:from-amber-600 hover:to-orange-700 transition-all duration-200 shadow-lg"
                    >
                      Reject
                    </button>
                  </>
                )}
                <button
                  onClick={() => {
                    handleDeletePlace(selectedPlace.id);
                  }}
                  className="flex-1 px-4 py-3 bg-gradient-to-r from-rose-500 to-red-600 text-white rounded-xl font-semibold hover:from-rose-600 hover:to-red-700 transition-all duration-200 shadow-lg"
                >
                  Delete
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Review Detail Modal */}
      {selectedReview && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl w-full max-w-3xl shadow-2xl max-h-[90vh] overflow-y-auto">
            <div className="sticky top-0 bg-gradient-to-r from-purple-500 to-pink-500 p-6 rounded-t-2xl">
              <div className="flex items-center justify-between">
                <h3 className="text-2xl font-black text-white">Review Details</h3>
                <button
                  onClick={() => setSelectedReview(null)}
                  className="p-2 hover:bg-white/20 rounded-lg transition-colors duration-200"
                >
                  <svg className="w-6 h-6 text-white" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" clipRule="evenodd" />
                  </svg>
                </button>
              </div>
            </div>

            <div className="p-6 space-y-6">
              {/* Reviewer Info */}
              <div className="bg-slate-50 p-4 rounded-xl">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Reviewer Name</label>
                    <p className="text-lg font-semibold text-slate-800 mt-1">{selectedReview.name}</p>
                  </div>
                  <div>
                    <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Email</label>
                    <p className="text-slate-800 mt-1">{selectedReview.email}</p>
                  </div>
                </div>
              </div>

              {/* Place & Visit Info */}
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Place Reviewed</label>
                  <p className="text-lg font-semibold text-slate-800 mt-1">{selectedReview.place}</p>
                </div>
                <div>
                  <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Visit Date</label>
                  <p className="text-slate-800 mt-1">{selectedReview.visit_date || 'Not specified'}</p>
                </div>
              </div>

              {/* Rating & Type */}
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Rating</label>
                  <div className="flex items-center gap-2 mt-2">
                    {[...Array(5)].map((_, i) => (
                      <svg
                        key={i}
                        className={`w-6 h-6 ${i < selectedReview.rating ? 'text-amber-400' : 'text-slate-300'}`}
                        fill="currentColor"
                        viewBox="0 0 20 20"
                      >
                        <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
                      </svg>
                    ))}
                    <span className="ml-2 text-xl font-black text-slate-800">{selectedReview.rating}/5</span>
                  </div>
                </div>
                <div>
                  <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Experience Type</label>
                  <p className="mt-2">
                    <span className="inline-flex items-center px-4 py-2 rounded-lg text-sm font-bold bg-purple-100 text-purple-700">
                      {selectedReview.type}
                    </span>
                  </p>
                </div>
              </div>

              {/* Recommendation */}
              <div>
                <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Would Recommend?</label>
                <p className="mt-2">
                  <span className={`inline-flex items-center px-4 py-2 rounded-lg text-sm font-bold ${
                    selectedReview.recommend === 'yes' 
                      ? 'bg-success-bg text-success' 
                      : 'bg-rose-100 text-rose-700'
                  }`}>
                    {selectedReview.recommend === 'yes' ? '👍 Yes' : '👎 No'}
                  </span>
                </p>
              </div>

              {/* Review Text */}
              <div>
                <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Review</label>
                <div className="mt-2 p-4 bg-slate-50 rounded-xl border border-slate-200">
                  <p className="text-slate-700 leading-relaxed whitespace-pre-wrap">{selectedReview.review}</p>
                </div>
              </div>

              {/* Images */}
              {selectedReview.images && selectedReview.images.length > 0 && (
                <div>
                  <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Photos ({selectedReview.images.length})</label>
                  <div className="mt-2 grid grid-cols-2 gap-4">
                    {selectedReview.images.map((img, idx) => (
                      <img
                        key={idx}
                        src={`${API}${img}`}
                        alt={`Review photo ${idx + 1}`}
                        className="w-full h-48 object-cover rounded-xl border border-slate-200"
                        onError={(e) => e.target.src = 'https://via.placeholder.com/400x300?text=Image+Not+Found'}
                      />
                    ))}
                  </div>
                </div>
              )}

              {/* Status */}
              <div>
                <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Status</label>
                <div className="mt-2">
                  <span className={`inline-flex items-center px-4 py-2 rounded-lg text-sm font-bold ${
                    selectedReview.status === 'pending' 
                      ? 'bg-orange-100 text-orange-700' 
                      : selectedReview.status === 'approved'
                      ? 'bg-success-bg text-success'
                      : 'bg-rose-100 text-rose-700'
                  }`}>
                    {selectedReview.status === 'pending' && '⏳ '}
                    {selectedReview.status === 'approved' && '✓ '}
                    {selectedReview.status === 'rejected' && '✗ '}
                    {selectedReview.status ? selectedReview.status.toUpperCase() : 'PENDING'}
                  </span>
                </div>
              </div>

              {/* Action Buttons */}
              <div className="flex gap-3 pt-4 border-t border-slate-200">
                <button
                  onClick={() => setSelectedReview(null)}
                  className="flex-1 px-4 py-3 bg-slate-100 text-slate-700 rounded-xl font-semibold hover:bg-slate-200 transition-colors duration-200"
                >
                  Close
                </button>
                {selectedReview.status === 'pending' && (
                  <>
                    <button
                      onClick={() => {
                        handleApproveReview(selectedReview.id);
                      }}
                      className="flex-1 px-4 py-3 bg-gradient-to-r from-success to-green-600 text-white rounded-xl font-semibold hover:from-success hover:to-green-700 transition-all duration-200 shadow-lg"
                    >
                      Approve
                    </button>
                    <button
                      onClick={() => {
                        handleRejectReview(selectedReview.id);
                      }}
                      className="flex-1 px-4 py-3 bg-gradient-to-r from-amber-500 to-orange-600 text-white rounded-xl font-semibold hover:from-amber-600 hover:to-orange-700 transition-all duration-200 shadow-lg"
                    >
                      Reject
                    </button>
                  </>
                )}
                <button
                  onClick={() => {
                    handleDeleteReview(selectedReview.id);
                  }}
                  className="flex-1 px-4 py-3 bg-gradient-to-r from-rose-500 to-red-600 text-white rounded-xl font-semibold hover:from-rose-600 hover:to-red-700 transition-all duration-200 shadow-lg"
                >
                  Delete
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Hotel Detail Modal */}
      {selectedHotel && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl w-full max-w-2xl shadow-2xl max-h-[90vh] overflow-y-auto">
            <div className="sticky top-0 bg-gradient-to-r from-blue-500 to-indigo-500 p-6 rounded-t-2xl">
              <div className="flex items-center justify-between">
                <h3 className="text-2xl font-black text-white">Hotel Details</h3>
                <button
                  onClick={() => setSelectedHotel(null)}
                  className="p-2 hover:bg-white/20 rounded-lg transition-colors duration-200"
                >
                  <svg className="w-6 h-6 text-white" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" clipRule="evenodd" />
                  </svg>
                </button>
              </div>
            </div>

            <div className="p-6 space-y-6">
              {selectedHotel.image_url && (
                <img 
                  src={`${API}${selectedHotel.image_url}`}
                  alt={selectedHotel.name}
                  className="w-full h-64 object-cover rounded-xl border border-slate-200"
                  onError={(e) => e.target.src = 'https://via.placeholder.com/800x400?text=No+Image'}
                />
              )}

              <div className="space-y-4">
                <div>
                  <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Hotel Name</label>
                  <p className="text-lg font-semibold text-slate-800 mt-1">{selectedHotel.name}</p>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Location</label>
                    <p className="text-slate-800 mt-1">{selectedHotel.location || 'N/A'}</p>
                  </div>
                  <div>
                    <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Price Range</label>
                    <p className="text-slate-800 mt-1">{selectedHotel.price_range || 'N/A'}</p>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Rating</label>
                    <p className="text-slate-800 mt-1">
                      {selectedHotel.rating ? `⭐ ${selectedHotel.rating}/5` : 'Not rated yet'}
                    </p>
                  </div>
                  <div>
                    <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Status</label>
                    <div className="mt-1">
                      <span className={`inline-flex items-center px-3 py-1 rounded-lg text-xs font-bold ${
                        selectedHotel.status === 'pending' 
                          ? 'bg-amber-100 text-amber-700' 
                          : selectedHotel.status === 'approved'
                          ? 'bg-success-bg text-success'
                          : 'bg-rose-100 text-rose-700'
                      }`}>
                        {selectedHotel.status === 'pending' && '⏳ '}
                        {selectedHotel.status === 'approved' && '✓ '}
                        {selectedHotel.status === 'rejected' && '✗ '}
                        {selectedHotel.status ? selectedHotel.status.toUpperCase() : 'APPROVED'}
                      </span>
                    </div>
                  </div>
                </div>

                <div>
                  <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Description</label>
                  <p className="text-slate-700 mt-1 leading-relaxed">{selectedHotel.description || 'No description provided'}</p>
                </div>

                <div>
                  <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Tags</label>
                  <div className="flex flex-wrap gap-2 mt-2">
                    {selectedHotel.tags ? selectedHotel.tags.split(',').map((tag, idx) => (
                      <span key={idx} className="px-3 py-1 bg-blue-100 text-blue-700 rounded-full text-sm font-semibold">
                        #{tag.trim()}
                      </span>
                    )) : <span className="text-slate-500">No tags</span>}
                  </div>
                </div>
              </div>

              <div className="flex gap-3 pt-4 border-t border-slate-200">
                <button
                  onClick={() => setSelectedHotel(null)}
                  className="flex-1 px-4 py-3 bg-slate-100 text-slate-700 rounded-xl font-semibold hover:bg-slate-200 transition-colors duration-200"
                >
                  Close
                </button>
                {selectedHotel.status === 'pending' && (
                  <>
                    <button
                      onClick={() => {
                        handleApproveHotel(selectedHotel.id);
                      }}
                      className="flex-1 px-4 py-3 bg-gradient-to-r from-success to-green-600 text-white rounded-xl font-semibold hover:from-success hover:to-green-700 transition-all duration-200 shadow-lg"
                    >
                      Approve
                    </button>
                    <button
                      onClick={() => {
                        handleRejectHotel(selectedHotel.id);
                      }}
                      className="flex-1 px-4 py-3 bg-gradient-to-r from-amber-500 to-orange-600 text-white rounded-xl font-semibold hover:from-amber-600 hover:to-orange-700 transition-all duration-200 shadow-lg"
                    >
                      Reject
                    </button>
                  </>
                )}
                <button
                  onClick={() => {
                    handleDeleteHotel(selectedHotel.id);
                  }}
                  className="flex-1 px-4 py-3 bg-gradient-to-r from-rose-500 to-red-600 text-white rounded-xl font-semibold hover:from-rose-600 hover:to-red-700 transition-all duration-200 shadow-lg"
                >
                  Delete
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Restaurant Detail Modal */}
      {selectedRestaurant && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl w-full max-w-2xl shadow-2xl max-h-[90vh] overflow-y-auto">
            <div className="sticky top-0 bg-gradient-to-r from-orange-500 to-red-500 p-6 rounded-t-2xl">
              <div className="flex items-center justify-between">
                <h3 className="text-2xl font-black text-white">Restaurant Details</h3>
                <button
                  onClick={() => setSelectedRestaurant(null)}
                  className="p-2 hover:bg-white/20 rounded-lg transition-colors duration-200"
                >
                  <svg className="w-6 h-6 text-white" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" clipRule="evenodd" />
                  </svg>
                </button>
              </div>
            </div>

            <div className="p-6 space-y-6">
              {selectedRestaurant.image_url && (
                <img 
                  src={`${API}${selectedRestaurant.image_url}`}
                  alt={selectedRestaurant.name}
                  className="w-full h-64 object-cover rounded-xl border border-slate-200"
                  onError={(e) => e.target.src = 'https://via.placeholder.com/800x400?text=No+Image'}
                />
              )}

              <div className="space-y-4">
                <div>
                  <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Restaurant Name</label>
                  <p className="text-lg font-semibold text-slate-800 mt-1">{selectedRestaurant.name}</p>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Location</label>
                    <p className="text-slate-800 mt-1">{selectedRestaurant.location || 'N/A'}</p>
                  </div>
                  <div>
                    <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Cuisine</label>
                    <p className="text-slate-800 mt-1">{selectedRestaurant.cuisine || 'N/A'}</p>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Price Level</label>
                    <p className="text-slate-800 mt-1">{selectedRestaurant.price_range || 'N/A'}</p>
                  </div>
                  <div>
                    <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Rating</label>
                    <p className="text-slate-800 mt-1">
                      {selectedRestaurant.rating ? `⭐ ${selectedRestaurant.rating}/5` : 'Not rated yet'}
                    </p>
                  </div>
                </div>

                <div>
                  <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Status</label>
                  <div className="mt-2">
                    <span className={`inline-flex items-center px-4 py-2 rounded-lg text-sm font-bold ${
                      selectedRestaurant.status === 'pending' 
                        ? 'bg-amber-100 text-amber-700' 
                        : selectedRestaurant.status === 'approved'
                        ? 'bg-success-bg text-success'
                        : 'bg-rose-100 text-rose-700'
                    }`}>
                      {selectedRestaurant.status === 'pending' && '⏳ '}
                      {selectedRestaurant.status === 'approved' && '✓ '}
                      {selectedRestaurant.status === 'rejected' && '✗ '}
                      {selectedRestaurant.status ? selectedRestaurant.status.toUpperCase() : 'APPROVED'}
                    </span>
                  </div>
                </div>

                <div>
                  <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Description</label>
                  <p className="text-slate-700 mt-1 leading-relaxed">{selectedRestaurant.description || 'No description provided'}</p>
                </div>

                <div>
                  <label className="text-sm font-bold text-slate-600 uppercase tracking-wide">Tags</label>
                  <div className="flex flex-wrap gap-2 mt-2">
                    {selectedRestaurant.tags ? selectedRestaurant.tags.split(',').map((tag, idx) => (
                      <span key={idx} className="px-3 py-1 bg-orange-100 text-orange-700 rounded-full text-sm font-semibold">
                        #{tag.trim()}
                      </span>
                    )) : <span className="text-slate-500">No tags</span>}
                  </div>
                </div>
              </div>

              <div className="flex gap-3 pt-4 border-t border-slate-200">
                <button
                  onClick={() => setSelectedRestaurant(null)}
                  className="flex-1 px-4 py-3 bg-slate-100 text-slate-700 rounded-xl font-semibold hover:bg-slate-200 transition-colors duration-200"
                >
                  Close
                </button>
                {selectedRestaurant.status === 'pending' && (
                  <>
                    <button
                      onClick={() => {
                        handleApproveRestaurant(selectedRestaurant.id);
                      }}
                      className="flex-1 px-4 py-3 bg-gradient-to-r from-success to-green-600 text-white rounded-xl font-semibold hover:from-success hover:to-green-700 transition-all duration-200 shadow-lg"
                    >
                      Approve
                    </button>
                    <button
                      onClick={() => {
                        handleRejectRestaurant(selectedRestaurant.id);
                      }}
                      className="flex-1 px-4 py-3 bg-gradient-to-r from-amber-500 to-orange-600 text-white rounded-xl font-semibold hover:from-amber-600 hover:to-orange-700 transition-all duration-200 shadow-lg"
                    >
                      Reject
                    </button>
                  </>
                )}
                <button
                  onClick={() => {
                    handleDeleteRestaurant(selectedRestaurant.id);
                  }}
                  className="flex-1 px-4 py-3 bg-gradient-to-r from-rose-500 to-red-600 text-white rounded-xl font-semibold hover:from-rose-600 hover:to-red-700 transition-all duration-200 shadow-lg"
                >
                  Delete
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Footer */}
      <footer className="bg-white border-t border-slate-200 text-slate-600 p-6 text-center text-sm mt-auto">
        <p className="font-semibold">Tourism Management System — Admin Portal</p>
        <p className="text-slate-500 mt-1">&copy; {new Date().getFullYear()} All rights reserved.</p>
      </footer>
    </div>
  );
}

