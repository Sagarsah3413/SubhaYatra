/**
 * Itinerary engine — pure, UI-free logic used by the Itinerary page:
 * destination data, rule-based itinerary generation, and the backend payload
 * mapping. Extracted from pages/Itinerary.jsx without behaviour changes.
 */

/**
 * Map a client-generated itinerary into the backend POST payload.
 *
 * Faithful to real generated data — dates and place_ids are sent as null
 * rather than fabricated, and total_budget stores the budget LEVEL string
 * (not an invented currency amount).
 *
 * dailyPlan → items: each activity in each day becomes one ItineraryItem row,
 * carrying day_number, place_name (the day's destination), a readable activity
 * string, a short note (the day's accommodation), and a running order_index.
 */
export const buildItineraryPayload = (generatedItinerary) => {
  const items = [];
  let orderIndex = 0;

  (generatedItinerary.dailyPlan || []).forEach((day) => {
    const dayActivities = Array.isArray(day.activities) ? day.activities : [];

    if (dayActivities.length === 0) {
      // No activity rows for this day — still record the day itself.
      items.push({
        day_number: day.day ?? null,
        place_id: null, // no real numeric id available — do not fabricate
        place_name: day.destination || '',
        activity: day.title || '',
        notes: day.accommodation || '',
        order_index: orderIndex++,
      });
      return;
    }

    dayActivities.forEach((act) => {
      // Activities are objects like { time, activity, ... }; build a readable
      // string. Fall back to the raw value if it's already a string.
      let activityText;
      if (act && typeof act === 'object') {
        activityText = act.time ? `${act.time} - ${act.activity}` : (act.activity || '');
      } else {
        activityText = String(act ?? '');
      }

      items.push({
        day_number: day.day ?? null,
        place_id: null, // no real numeric id available — do not fabricate
        place_name: day.destination || '',
        activity: activityText,
        notes: day.accommodation || '',
        order_index: orderIndex++,
      });
    });
  });

  return {
    title: generatedItinerary.title,
    description: generatedItinerary.summary,
    // Store the budget level string; never invent a currency amount here.
    total_budget: String(generatedItinerary.budgetLevel),
    is_public: false,
    // The generator has no real calendar dates — send null, do not fabricate.
    start_date: null,
    end_date: null,
    items,
  };
};

// Enhanced Nepal destinations data with more comprehensive information
export const nepalDestinations = {
  kathmandu: {
    name: 'Kathmandu',
    days: 3,
    attractions: [
      'Kathmandu Durbar Square', 'Swayambhunath Temple (Monkey Temple)', 
      'Boudhanath Stupa', 'Pashupatinath Temple', 'Thamel District',
      'Garden of Dreams', 'Patan Durbar Square', 'Bhaktapur Durbar Square'
    ],
    activities: [
      'Heritage site exploration', 'Cultural tours', 'Traditional shopping', 
      'Local food tours', 'Photography walks', 'Rickshaw rides',
      'Pottery workshops', 'Temple ceremonies'
    ],
    accommodation: {
      budget: 'Guesthouse in Thamel',
      mid: 'Heritage Boutique Hotel',
      luxury: '5-Star Heritage Resort'
    },
    dailyCost: { budget: 35, mid: 65, luxury: 120 },
    transportation: 'Walking, taxi, rickshaw',
    highlights: 'UNESCO World Heritage Sites, vibrant culture, ancient architecture'
  },
  pokhara: {
    name: 'Pokhara',
    days: 4,
    attractions: [
      'Phewa Lake', 'Sarangkot Sunrise Point', 'World Peace Pagoda', 
      'Devi\'s Fall', 'Gupteshwor Cave', 'International Mountain Museum',
      'Begnas Lake', 'Mahendra Cave', 'Bindabasini Temple'
    ],
    activities: [
      'Paragliding', 'Boating on Phewa Lake', 'Sunrise viewing', 
      'Cave exploration', 'Mountain biking', 'Zip-lining',
      'Ultralight flights', 'Yoga sessions', 'Lakeside walks'
    ],
    accommodation: {
      budget: 'Lakeside Guesthouse',
      mid: 'Lake View Resort',
      luxury: 'Luxury Mountain Resort'
    },
    dailyCost: { budget: 40, mid: 75, luxury: 140 },
    transportation: 'Walking, boat, taxi',
    highlights: 'Adventure sports, stunning lake views, Himalayan panorama'
  },
  chitwan: {
    name: 'Chitwan National Park',
    days: 3,
    attractions: [
      'Jungle Safari', 'Elephant Breeding Center', 'Tharu Cultural Program', 
      'Rapti River', 'Bis Hazari Tal', 'Crocodile Breeding Center',
      'Tharu Village', 'Sunset Point'
    ],
    activities: [
      'Jeep safari', 'Elephant safari', 'Bird watching', 
      'Cultural shows', 'Canoe rides', 'Nature walks',
      'Village tours', 'Wildlife photography'
    ],
    accommodation: {
      budget: 'Jungle Lodge',
      mid: 'Safari Resort',
      luxury: 'Luxury Jungle Resort'
    },
    dailyCost: { budget: 50, mid: 85, luxury: 160 },
    transportation: 'Jeep, elephant, canoe',
    highlights: 'Wildlife encounters, cultural immersion, pristine nature'
  },
  everest: {
    name: 'Everest Region',
    days: 14,
    attractions: [
      'Everest Base Camp', 'Kala Patthar', 'Namche Bazaar', 
      'Tengboche Monastery', 'Sagarmatha National Park', 'Sherpa Museum',
      'Everest View Hotel', 'Gokyo Lakes', 'Cho La Pass'
    ],
    activities: [
      'High-altitude trekking', 'Mountain photography', 'Cultural immersion', 
      'Monastery visits', 'Acclimatization hikes', 'Sherpa interactions',
      'Sunrise viewing', 'Alpine lake visits'
    ],
    accommodation: {
      budget: 'Tea House Lodge',
      mid: 'Mountain Lodge',
      luxury: 'Premium Mountain Resort'
    },
    dailyCost: { budget: 45, mid: 70, luxury: 120 },
    transportation: 'Trekking, domestic flights',
    highlights: 'World\'s highest peak, Sherpa culture, breathtaking landscapes'
  },
  annapurna: {
    name: 'Annapurna Region',
    days: 12,
    attractions: [
      'Annapurna Base Camp', 'Poon Hill', 'Thorong La Pass', 
      'Muktinath Temple', 'Ghandruk Village', 'Tatopani Hot Springs',
      'Jomsom', 'Kagbeni', 'Marpha Village'
    ],
    activities: [
      'Circuit trekking', 'Sunrise viewing', 'Cultural visits', 
      'Hot spring relaxation', 'Apple brandy tasting', 'Monastery visits',
      'Village homestays', 'Photography expeditions'
    ],
    accommodation: {
      budget: 'Tea House',
      mid: 'Mountain Lodge',
      luxury: 'Premium Trek Lodge'
    },
    dailyCost: { budget: 40, mid: 65, luxury: 110 },
    transportation: 'Trekking, jeep, domestic flights',
    highlights: 'Diverse landscapes, cultural diversity, mountain panoramas'
  },
  lumbini: {
    name: 'Lumbini',
    days: 2,
    attractions: [
      'Maya Devi Temple', 'Ashoka Pillar', 'World Peace Pagoda',
      'Lumbini Museum', 'Sacred Garden', 'Monasteries Zone',
      'Kapilvastu', 'Tilaurakot'
    ],
    activities: [
      'Pilgrimage tours', 'Meditation sessions', 'Cultural exploration',
      'Archaeological site visits', 'Peaceful walks', 'Spiritual ceremonies'
    ],
    accommodation: {
      budget: 'Pilgrim Guesthouse',
      mid: 'Heritage Hotel',
      luxury: 'Luxury Pilgrimage Resort'
    },
    dailyCost: { budget: 30, mid: 55, luxury: 100 },
    transportation: 'Walking, bicycle, rickshaw',
    highlights: 'Birthplace of Buddha, spiritual significance, peaceful atmosphere'
  }
};

// Enhanced itinerary generator with comprehensive planning using database places
export const generateItinerary = (formData) => {
  try {
    const { duration, selectedPlaces, budget = 'mid' } = formData;
    
    console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
    console.log('🎯 GENERATING ITINERARY');
    console.log('📅 Requested Duration:', duration, 'days');
    console.log('📍 Selected Places:', selectedPlaces.length);
    console.log('💰 Budget Level:', budget);
    console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
    
    if (!selectedPlaces || selectedPlaces.length === 0) {
      console.error('No valid destinations selected');
      return null;
    }

    // Estimate days per destination based on type and activities
    const estimateDays = (place) => {
      const type = (place.type || '').toLowerCase();
      const activities = (place.activities || '').toLowerCase();
      
      // Trekking destinations need more days
      if (type.includes('trek') || activities.includes('trek')) return 7;
      // Adventure/nature destinations
      if (type.includes('adventure') || type.includes('natural')) return 4;
      // Cultural/religious sites
      if (type.includes('cultural') || type.includes('religious')) return 3;
      // Urban/city destinations
      if (type.includes('urban') || type.includes('city')) return 3;
      // Default
      return 3;
    };

    const totalRecommendedDays = selectedPlaces.reduce((sum, place) => sum + estimateDays(place), 0);
    let remainingDays = duration;
    const destinationDays = [];

    // Distribute days across destinations, ensuring we don't exceed the total duration
    selectedPlaces.forEach((place, index) => {
      if (index === selectedPlaces.length - 1) {
        // Last destination gets all remaining days (at least 1)
        destinationDays.push(Math.max(1, remainingDays));
      } else {
        // Calculate proportional days but ensure we have enough days left for remaining destinations
        const proportionalDays = Math.max(1, Math.round((estimateDays(place) / totalRecommendedDays) * duration));
        const minDaysNeeded = selectedPlaces.length - index - 1; // At least 1 day per remaining destination
        const assignedDays = Math.min(proportionalDays, remainingDays - minDaysNeeded);
        destinationDays.push(Math.max(1, assignedDays));
        remainingDays -= Math.max(1, assignedDays);
      }
    });

    console.log('📅 Duration requested:', duration);
    console.log('📍 Destinations:', selectedPlaces.length);
    console.log('🗓️ Days per destination:', destinationDays);
    console.log('✅ Total days allocated:', destinationDays.reduce((sum, d) => sum + d, 0));

    let currentDay = 1;
    const dailyPlan = [];

    selectedPlaces.forEach((place, destIndex) => {
      const daysInDest = destinationDays[destIndex];
      
      // Parse activities and attractions
      const activities = place.activities ? place.activities.split(',').map(a => a.trim()).filter(a => a) : [];
      const tags = place.tags ? place.tags.split(',').map(t => t.trim()).filter(t => t) : [];
      
      // Determine accommodation based on place type and budget
      const getAccommodation = () => {
        const type = (place.type || '').toLowerCase();
        if (type.includes('trek')) {
          return budget === 'budget' ? 'Tea House Lodge' :
                 budget === 'luxury' ? 'Premium Mountain Lodge' : 'Mountain Lodge';
        }
        return budget === 'budget' ? 'Guesthouse' :
               budget === 'luxury' ? 'Luxury Resort' : 'Mid-range Hotel';
      };
      
      // STRICT CHECK: Stop if we've reached the duration limit
      for (let dayInDest = 0; dayInDest < daysInDest && currentDay <= duration; dayInDest++) {
        const dayActivities = [];
        
        if (dayInDest === 0) {
          // Arrival day
          dayActivities.push({
            time: '10:00 - 12:00',
            activity: `Arrive in ${place.name} and check-in`,
            type: 'logistics',
            description: `Settle into your ${getAccommodation()} and get oriented`
          });
          
          dayActivities.push({
            time: '14:00 - 17:00',
            activity: tags[0] ? `Explore ${tags[0]}` : `${place.name} orientation walk`,
            type: 'sightseeing',
            description: place.description || 'Get your first taste of the local culture and atmosphere'
          });
          
          dayActivities.push({
            time: '18:00 - 20:00',
            activity: 'Welcome dinner and local cuisine',
            type: 'dining',
            description: 'Try authentic local dishes and plan upcoming days'
          });
        } else if (dayInDest === daysInDest - 1 && daysInDest > 1) {
          // Departure day
          dayActivities.push({
            time: '08:00 - 11:00',
            activity: activities[dayInDest % activities.length] || 'Final exploration',
            type: 'activity',
            description: 'Last chance to experience the highlights'
          });
          
          dayActivities.push({
            time: '11:30 - 13:00',
            activity: 'Check-out and departure preparations',
            type: 'logistics',
            description: 'Pack up and prepare for next destination or departure'
          });
        } else {
          // Full day
          dayActivities.push({
            time: '08:00 - 11:30',
            activity: tags[dayInDest % tags.length] || `${place.name} morning exploration`,
            type: 'sightseeing',
            description: 'Start the day with the most popular attractions'
          });
          
          dayActivities.push({
            time: '13:00 - 17:00',
            activity: activities[dayInDest % activities.length] || 'Cultural activities',
            type: 'activity',
            description: place.description || 'Immerse yourself in local experiences and adventures'
          });
          
          dayActivities.push({
            time: '17:30 - 19:00',
            activity: tags[(dayInDest + 1) % tags.length] || 'Evening exploration',
            type: 'sightseeing',
            description: 'Discover more attractions in the golden hour'
          });
          
          dayActivities.push({
            time: '19:30 - 21:00',
            activity: 'Dinner and cultural experience',
            type: 'dining',
            description: 'Enjoy local cuisine and evening entertainment'
          });
        }

        // Calculate costs based on budget
        const baseCost = budget === 'budget' ? 35 : budget === 'luxury' ? 120 : 65;
        const mealCosts = budget === 'budget' ? [6, 10, 12] : 
                         budget === 'luxury' ? [15, 25, 35] : [8, 15, 20];

        dailyPlan.push({
          day: currentDay,
          destination: place.name,
          title: `Day ${currentDay}: ${place.name}${dayInDest === 0 ? ' (Arrival)' : dayInDest === daysInDest - 1 && daysInDest > 1 ? ' (Departure)' : ''}`,
          activities: dayActivities,
          accommodation: getAccommodation(),
          meals: [
            { meal: 'Breakfast', cost: mealCosts[0], included: dayInDest > 0 },
            { meal: 'Lunch', cost: mealCosts[1], included: true },
            { meal: 'Dinner', cost: mealCosts[2], included: true }
          ],
          dailyCost: baseCost,
          transportation: place.transportation || 'Local transport',
          highlights: `${place.type || 'Destination'} - ${place.best_season || 'Year-round'}`,
          tips: generateDayTips(place, dayInDest, budget),
          placeData: place
        });

        currentDay++;
      }
    });

    const accommodationCost = dailyPlan.reduce((sum, day) => sum + day.dailyCost, 0);
    const mealCost = dailyPlan.reduce((sum, day) => 
      sum + day.meals.reduce((mealSum, meal) => mealSum + (meal.included ? meal.cost : 0), 0), 0
    );
    const transportationCost = Math.round(duration * (budget === 'budget' ? 15 : budget === 'luxury' ? 40 : 25));
    const activitiesCost = Math.round(duration * (budget === 'budget' ? 20 : budget === 'luxury' ? 60 : 35));
    
    const totalCost = accommodationCost + mealCost + transportationCost + activitiesCost;

    // VALIDATION: Ensure we generated exactly the requested number of days
    const actualDays = dailyPlan.length;
    if (actualDays !== duration) {
      console.warn(`⚠️ Generated ${actualDays} days but requested ${duration} days`);
    } else {
      console.log(`✅ Successfully generated exactly ${duration} days as requested`);
    }

    const result = {
      title: `${duration}-Day ${selectedPlaces.map(p => p.name).join(' & ')} Adventure`,
      duration: `${duration} Days`,
      destinations: selectedPlaces.map(p => p.name),
      budgetLevel: budget,
      dailyPlan,
      costBreakdown: {
        accommodation: accommodationCost,
        meals: mealCost,
        transportation: transportationCost,
        activities: activitiesCost,
        total: totalCost
      },
      totalCost,
      createdAt: new Date().toLocaleDateString(),
      summary: generateItinerarySummary(selectedPlaces, duration, budget)
    };

    console.log('Generated comprehensive itinerary from database:', result);
    console.log(`📊 Final check: Requested ${duration} days, Generated ${dailyPlan.length} days`);
    return result;
  } catch (error) {
    console.error('Error in generateItinerary:', error);
    return null;
  }
};

export const generateDayTips = (place, dayIndex, budget) => {
  const tips = [
    `Best time to visit ${place.name} is ${place.best_season || 'year-round'}`,
    `Don't forget to try the local specialties and traditional cuisine`,
    `Carry cash as many local vendors don't accept cards`,
    `Respect local customs and dress modestly when visiting religious sites`,
    `Stay hydrated and use sunscreen, especially at higher altitudes`
  ];
  
  if (place.difficulty_level) {
    tips.push(`Difficulty level: ${place.difficulty_level} - plan accordingly`);
  }
  
  if (budget === 'budget') {
    tips.push('Look for local eateries and guesthouses for authentic experiences at lower costs');
  } else if (budget === 'luxury') {
    tips.push('Consider hiring a private guide for personalized experiences');
  }
  
  return tips[dayIndex % tips.length];
};

export const generateItinerarySummary = (places, duration, budget) => {
  const destNames = places.map(p => p.name).join(', ');
  const budgetDesc = budget === 'budget' ? 'budget-friendly' : 
                    budget === 'luxury' ? 'luxury' : 'mid-range';
  
  return `A ${duration}-day ${budgetDesc} adventure through ${destNames}, featuring cultural immersion, natural beauty, and authentic Nepalese experiences.`;
};
