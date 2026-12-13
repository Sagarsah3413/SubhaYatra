import PlaceShelf from "../components/home/PlaceShelf";

import Shivapuri from "../assets/Nature/Shivapuri.jpeg";
import Lomanthang from "../assets/Nature/Lomanthang.jpeg";
import Langtang from "../assets/Nature/Langtang.jpeg";
import Bardiya from "../assets/Nature/Bardiya.jpeg";
import Khaptad from "../assets/Nature/Khaptad.jpeg";
import Gosaikunda from "../assets/Nature/Gosaikunda.jpeg";
import Shuklaphanta from "../assets/Nature/Shuklaphanta.jpeg";
import Ghandruk from "../assets/Nature/Ghandruk.jpeg";

const places = [
  { 
    id: 1, 
    name: "Shivapuri National Park", 
    img: Shivapuri,
    rating: 4.6,
    category: "National Park",
    description: "Pristine forest sanctuary with diverse wildlife and hiking trails",
    elevation: "2,732m",
    highlight: "Bird Watching"
  },
  { 
    id: 2, 
    name: "Lomanthang (Upper Mustang)", 
    img: Lomanthang,
    rating: 4.8,
    category: "Desert Landscape",
    description: "Ancient walled city in the trans-Himalayan desert region",
    elevation: "3,840m",
    highlight: "Forbidden Kingdom"
  },
  { 
    id: 3, 
    name: "Langtang Valley", 
    img: Langtang,
    rating: 4.9,
    category: "Alpine Valley",
    description: "Spectacular valley trek through rhododendron forests and glacial landscapes",
    elevation: "4,984m",
    highlight: "Glacier Views"
  },
  { 
    id: 4, 
    name: "Bardiya National Park", 
    img: Bardiya,
    rating: 4.7,
    category: "Wildlife Reserve",
    description: "Largest national park in Nepal's Terai region with Bengal tigers",
    elevation: "152m",
    highlight: "Tiger Safari"
  },
  { 
    id: 5, 
    name: "Khaptad National Park", 
    img: Khaptad,
    rating: 4.5,
    category: "Highland Plateau",
    description: "Peaceful plateau with rolling grasslands and spiritual significance",
    elevation: "3,050m",
    highlight: "Meditation Retreat"
  },
  { 
    id: 6, 
    name: "Gosaikunda Lake", 
    img: Gosaikunda,
    rating: 4.8,
    category: "Sacred Lake",
    description: "Holy alpine lake surrounded by towering peaks and prayer flags",
    elevation: "4,380m",
    highlight: "Pilgrimage Site"
  },
  { 
    id: 7, 
    name: "Shuklaphanta Wildlife Reserve", 
    img: Shuklaphanta,
    rating: 4.4,
    category: "Grassland Reserve",
    description: "Vast grassland ecosystem home to swamp deer and diverse bird species",
    elevation: "174m",
    highlight: "Swamp Deer"
  },
  { 
    id: 8, 
    name: "Ghandruk Village", 
    img: Ghandruk,
    rating: 4.7,
    category: "Mountain Village",
    description: "Traditional Gurung village with stunning Annapurna mountain views",
    elevation: "1,940m",
    highlight: "Cultural Experience"
  },
];

export default function NaturePlaces() {
  return (
    <PlaceShelf
      id="nature"
      title="Wild Nepal"
      intro="National parks, high lakes and quiet villages for when you want space."
      items={places}
      region="Nepal"
      viewAllTo="/all-nature-places"
      viewAllLabel="See all nature places"
    />
  );
}
