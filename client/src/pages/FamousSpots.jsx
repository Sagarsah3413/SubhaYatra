import PlaceShelf from "../components/home/PlaceShelf";

// Importing famous tourist spot images
import Pokhara from "../assets/Fspots/Pokhara.jpg";
import lumbini from "../assets/Fspots/Lumbini.jpeg";
import chitwan from "../assets/Fspots/Chitwan.jpeg";
import ABC from "../assets/Fspots/ABC.jpeg";
import Mustang from "../assets/Fspots/Mustang.jpeg";
import Pashupatinath from "../assets/Fspots/Pashupatinath.jpeg";
import Swayambhunath from "../assets/Fspots/Swayambhunath.jpeg";
import Nagarkot from "../assets/Fspots/Nagarkot.jpeg";

const spots = [
  { 
    id: 1, 
    name: "Pokhara", 
    img: Pokhara,
    rating: 4.9,
    category: "Lake City",
    description: "Serene lakes surrounded by towering Himalayan peaks",
    visitors: "2M+ annually",
    highlight: "Adventure Hub"
  },
  { 
    id: 2, 
    name: "Lumbini", 
    img: lumbini,
    rating: 4.8,
    category: "UNESCO Site",
    description: "Sacred birthplace of Lord Buddha and pilgrimage destination",
    visitors: "500K+ annually",
    highlight: "Spiritual Journey"
  },
  { 
    id: 3, 
    name: "Chitwan National Park", 
    img: chitwan,
    rating: 4.7,
    category: "Wildlife Reserve",
    description: "UNESCO World Heritage wildlife sanctuary with diverse fauna",
    visitors: "300K+ annually",
    highlight: "Wildlife Safari"
  },
  { 
    id: 4, 
    name: "Annapurna Base Camp", 
    img: ABC,
    rating: 4.9,
    category: "Trekking",
    description: "World-renowned trekking route through diverse landscapes",
    visitors: "150K+ annually",
    highlight: "Epic Trek"
  },
  { 
    id: 5, 
    name: "Upper Mustang", 
    img: Mustang,
    rating: 4.6,
    category: "Hidden Kingdom",
    description: "Ancient forbidden kingdom with unique Tibetan culture",
    visitors: "25K+ annually",
    highlight: "Exclusive Access"
  },
  { 
    id: 6, 
    name: "Pashupatinath", 
    img: Pashupatinath,
    rating: 4.8,
    category: "Hindu Temple",
    description: "Sacred Hindu temple complex on the banks of Bagmati River",
    visitors: "1M+ annually",
    highlight: "Sacred Site"
  },
  { 
    id: 7, 
    name: "Swayambhunath", 
    img: Swayambhunath,
    rating: 4.7,
    category: "Buddhist Stupa",
    description: "Ancient Buddhist stupa offering panoramic valley views",
    visitors: "800K+ annually",
    highlight: "Monkey Temple"
  },
  { 
    id: 8, 
    name: "Nagarkot", 
    img: Nagarkot,
    rating: 4.5,
    category: "Hill Station",
    description: "Popular hill station famous for sunrise and mountain views",
    visitors: "400K+ annually",
    highlight: "Sunrise Views"
  },
];

export default function FamousSpots() {
  return (
    <PlaceShelf
      id="famous"
      title="The places everyone talks about"
      intro="Lakes, jungle, pilgrimage sites and base camps that anchor most first trips."
      items={spots}
      region="Nepal"
      viewAllTo="/all-famous-spots"
      viewAllLabel="See all famous spots"
    />
  );
}
