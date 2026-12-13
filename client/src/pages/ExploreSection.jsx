import PlaceShelf from "../components/home/PlaceShelf";

// ✅ Import all images
import Basantapur from "../assets/Basantapur.jpeg";
import Bhainsepati from "../assets/Bhainsepati.jpeg";
import BhaktapurDurbarSquare from "../assets/Bhaktapur-Durbar-Square.jpeg";
import Boudhanath from "../assets/Boudhanath-Stupa.jpeg";
import ChanguNarayan from "../assets/Changu-Narayan-Temple.jpeg";
import Dakshinkali from "../assets/Dakshinkali-Temple.jpeg";
import KathmanduDurbar from "../assets/Kathmandu-Durbar-Square.jpeg";
import Kathmandu from "../assets/Kathmandu.jpeg";

// ✅ Enhanced spots data with professional details
const spots = [
  { 
    id: 1, 
    name: "Basantapur Durbar Square", 
    img: Basantapur,
    rating: 4.8,
    category: "Heritage Site",
    description: "Ancient royal palace complex with stunning architecture"
  },
  { 
    id: 2, 
    name: "Bhainsepati", 
    img: Bhainsepati,
    rating: 4.5,
    category: "Cultural Site",
    description: "Traditional Newari settlement with authentic culture"
  },
  { 
    id: 3, 
    name: "Bhaktapur Durbar Square", 
    img: BhaktapurDurbarSquare,
    rating: 4.9,
    category: "UNESCO Site",
    description: "Medieval city showcasing exquisite craftsmanship"
  },
  { 
    id: 4, 
    name: "Boudhanath Stupa", 
    img: Boudhanath,
    rating: 4.7,
    category: "Buddhist Site",
    description: "One of the largest Buddhist stupas in the world"
  },
  { 
    id: 5, 
    name: "Changu Narayan Temple", 
    img: ChanguNarayan,
    rating: 4.6,
    category: "Hindu Temple",
    description: "Ancient temple dedicated to Lord Vishnu"
  },
  { 
    id: 6, 
    name: "Dakshinkali Temple", 
    img: Dakshinkali,
    rating: 4.4,
    category: "Hindu Temple",
    description: "Sacred temple dedicated to Goddess Kali"
  },
  { 
    id: 7, 
    name: "Kathmandu Durbar Square", 
    img: KathmanduDurbar,
    rating: 4.8,
    category: "Royal Palace",
    description: "Historic seat of royalty with magnificent palaces"
  },
  { 
    id: 8, 
    name: "Kathmandu City View", 
    img: Kathmandu,
    rating: 4.3,
    category: "City Experience",
    description: "Panoramic views of the bustling capital city"
  },
];

export default function ExploreSection() {
  return (
    <PlaceShelf
      id="valley"
      title="Around Kathmandu Valley"
      intro="Durbar squares, stupas and Newari towns — most within an hour of the city."
      items={spots}
      region="Kathmandu Valley"
      viewAllTo="/all-places-detail"
      viewAllLabel="See all valley places"
    />
  );
}
